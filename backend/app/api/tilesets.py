import io
import re
import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from PIL import Image
from app.config import settings
from app.database import get_db
from app.core.slicer import TileSlicer
from app.core.storage_paths import resolve_storage_path, to_storage_relative
from app.schemas.tilesets import TilesetResponse, TileInfo

router = APIRouter(prefix="/tilesets", tags=["tilesets"])

PNG_MAGIC_BYTES = b"\x89PNG\r\n\x1a\n"
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16 MB
MAX_DIMENSION = 4096
MIN_DIMENSION = 16
MAX_TOTAL_PIXELS = 4096 * 4096  # 16,777,216 pixels (decompression bomb guard)

# Configure Pillow decompression bomb protection
Image.MAX_IMAGE_PIXELS = MAX_TOTAL_PIXELS

def sanitize_filename(filename: str) -> str:
    """Sanitizes filename and prevents directory traversal attacks."""
    clean_name = Path(filename).name
    clean_name = re.sub(r'[^a-zA-Z0-9_.-]', '_', clean_name)
    if not clean_name.lower().endswith(".png"):
        clean_name += ".png"
    return clean_name

@router.post("/{project_id}/upload", response_model=TilesetResponse)
async def upload_tileset(
    project_id: str,
    file: UploadFile = File(...),
    tile_width: int = Form(16),
    tile_height: int = Form(16),
    margin: int = Form(0),
    spacing: int = Form(0)
):
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")

    # Read and validate payload size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Uploaded file exceeds maximum size limit of {MAX_FILE_SIZE // (1024 * 1024)}MB"
        )
    if len(content) < 8:
        conn.close()
        raise HTTPException(status_code=400, detail="Uploaded file is empty or corrupted")

    # Validate PNG magic bytes
    if not content.startswith(PNG_MAGIC_BYTES):
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Invalid image format: File header does not match standard PNG signature (magic bytes)"
        )

    # Validate parameters
    if tile_width <= 0 or tile_height <= 0:
        conn.close()
        raise HTTPException(status_code=400, detail="tile_width and tile_height must be positive integers")
    if margin < 0 or spacing < 0:
        conn.close()
        raise HTTPException(status_code=400, detail="margin and spacing must be non-negative integers")

    # Validate Pillow image decoding and integrity
    try:
        verify_img = Image.open(io.BytesIO(content))
        verify_img.verify()
    except Image.DecompressionBombError as dbe:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"Decompression bomb detected: Image exceeds maximum allowable pixel limit ({MAX_TOTAL_PIXELS} px)"
        )
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Corrupted or invalid PNG stream: {str(e)}")

    try:
        img = Image.open(io.BytesIO(content))
        img.load()
    except Image.DecompressionBombError as dbe:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"Decompression bomb detected: Image exceeds maximum allowable pixel limit ({MAX_TOTAL_PIXELS} px)"
        )
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Failed to decode PNG image: {str(e)}")

    width, height = img.size
    if width < MIN_DIMENSION or height < MIN_DIMENSION:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"Tileset image dimensions ({width}x{height}) must be at least {MIN_DIMENSION}x{MIN_DIMENSION}px"
        )
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"Tileset image dimensions ({width}x{height}) exceed maximum allowed dimension ({MAX_DIMENSION}px)"
        )

    # Validate slicer configuration
    try:
        slicer = TileSlicer(tile_width=tile_width, tile_height=tile_height, margin=margin, spacing=spacing)
        sliced_tiles = slicer.slice_image(img)
    except ValueError as ve:
        conn.close()
        raise HTTPException(status_code=400, detail=str(ve))

    # Safe filesystem persistence
    tileset_id = f"ts_{uuid.uuid4().hex[:8]}"
    project_dir = settings.UPLOAD_DIR / project_id / "tileset"
    project_dir.mkdir(parents=True, exist_ok=True)

    safe_filename = sanitize_filename(file.filename or "tileset.png")
    file_path = project_dir / safe_filename
    with open(file_path, "wb") as f:
        f.write(content)

    tiles_dir = project_dir / "sliced"
    # Clean previous sliced tiles if re-uploading
    if tiles_dir.exists():
        shutil.rmtree(tiles_dir, ignore_errors=True)
    tiles_dir.mkdir(parents=True, exist_ok=True)

    tile_infos = []
    unique_hashes = set()

    for t in sliced_tiles:
        idx = t["index"]
        t_img = t["image"]
        tile_filename = f"{idx}.png"
        t_path = tiles_dir / tile_filename
        t_img.save(t_path, format="PNG")

        if not t["is_empty"]:
            unique_hashes.add(t["hash"])
        tile_infos.append(TileInfo(
            index=idx,
            x=t["x"],
            y=t["y"],
            width=t["width"],
            height=t["height"],
            is_empty=t["is_empty"],
            transparency_ratio=t["transparency_ratio"],
            dominant_color=t["dominant_color"],
            hash=t["hash"],
            url=f"/api/tilesets/{project_id}/tiles/{idx}.png"
        ))

    total_tiles = len(sliced_tiles)
    unique_tiles = len(unique_hashes)

    # Upsert or replace in database
    conn.execute("DELETE FROM tilesets WHERE project_id = ?", (project_id,))
    conn.execute(
        """
        INSERT INTO tilesets (id, project_id, filename, filepath, width, height, tile_width, tile_height, total_tiles, unique_tiles)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (tileset_id, project_id, safe_filename, to_storage_relative(file_path), width, height, tile_width, tile_height, total_tiles, unique_tiles)
    )
    conn.execute("UPDATE projects SET has_tileset = 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

    return TilesetResponse(
        id=tileset_id,
        project_id=project_id,
        filename=safe_filename,
        width=width,
        height=height,
        tile_width=tile_width,
        tile_height=tile_height,
        margin=margin,
        spacing=spacing,
        total_tiles=total_tiles,
        unique_tiles=unique_tiles,
        tiles=tile_infos
    )

@router.get("/{project_id}", response_model=TilesetResponse)
def get_project_tileset(project_id: str):
    """Retrieves current tileset metadata and sliced tiles for a project."""
    conn = get_db()
    row = conn.execute("SELECT * FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No tileset uploaded for this project")

    tiles_dir = settings.UPLOAD_DIR / project_id / "tileset" / "sliced"
    tile_infos = []

    # Reconstruct tile metadata from slices (slicing & caching on-demand if needed)
    img_path = resolve_storage_path(row["filepath"])
    if img_path.exists():
        try:
            img = Image.open(img_path)
            slicer = TileSlicer(tile_width=row["tile_width"], tile_height=row["tile_height"])
            sliced = slicer.slice_image(img)
            if not tiles_dir.exists():
                tiles_dir.mkdir(parents=True, exist_ok=True)
                for t in sliced:
                    tile_img = t.get("image")
                    if tile_img is not None:
                        tile_img.save(str(tiles_dir / f"{t['index']}.png"))
            for t in sliced:
                idx = t["index"]
                tile_infos.append(TileInfo(
                    index=idx,
                    x=t["x"],
                    y=t["y"],
                    width=t["width"],
                    height=t["height"],
                    is_empty=t["is_empty"],
                    transparency_ratio=t["transparency_ratio"],
                    dominant_color=t["dominant_color"],
                    hash=t["hash"],
                    url=f"/api/tilesets/{project_id}/tiles/{idx}.png"
                ))
        except Exception:
            pass

    return TilesetResponse(
        id=row["id"],
        project_id=row["project_id"],
        filename=row["filename"],
        width=row["width"],
        height=row["height"],
        tile_width=row["tile_width"],
        tile_height=row["tile_height"],
        total_tiles=row["total_tiles"],
        unique_tiles=row["unique_tiles"],
        tiles=tile_infos
    )

@router.get("/{project_id}/tiles/{tile_index}.png")
def get_tile_image(project_id: str, tile_index: int):
    tile_path = settings.UPLOAD_DIR / project_id / "tileset" / "sliced" / f"{tile_index}.png"
    if not tile_path.exists():
        raise HTTPException(status_code=404, detail="Tile image not found")
    return FileResponse(str(tile_path), media_type="image/png")


@router.get("/{project_id}/image")
def get_tileset_atlas_image(project_id: str):
    """Serves the original uploaded tileset PNG atlas for the project."""
    conn = get_db()
    row = conn.execute("SELECT filepath FROM tilesets WHERE project_id = ?", (project_id,)).fetchone()
    conn.close()
    if not row or not row["filepath"]:
        raise HTTPException(status_code=404, detail="Tileset not found")
    img_path = resolve_storage_path(row["filepath"])
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Tileset image file missing")
    return FileResponse(str(img_path), media_type="image/png")
