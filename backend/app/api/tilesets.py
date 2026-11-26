import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from PIL import Image
from app.config import settings
from app.database import get_db
from app.core.slicer import TileSlicer
from app.schemas.tilesets import TilesetResponse, TileInfo

router = APIRouter(prefix="/tilesets", tags=["tilesets"])

@router.post("/{project_id}/upload", response_model=TilesetResponse)
async def upload_tileset(
    project_id: str,
    file: UploadFile = File(...),
    tile_width: int = Form(16),
    tile_height: int = Form(16)
):
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")
        
    tileset_id = f"ts_{uuid.uuid4().hex[:8]}"
    project_dir = settings.UPLOAD_DIR / project_id / "tileset"
    project_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = project_dir / file.filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Open image and slice
    try:
        img = Image.open(file_path)
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Invalid image file: {str(e)}")

    width, height = img.size
    slicer = TileSlicer(tile_width=tile_width, tile_height=tile_height)
    sliced_tiles = slicer.slice_image(img)
    
    tiles_dir = project_dir / "sliced"
    tiles_dir.mkdir(parents=True, exist_ok=True)
    
    tile_infos = []
    unique_hashes = set()
    
    for t in sliced_tiles:
        idx = t["index"]
        t_img = t["image"]
        tile_filename = f"{idx}.png"
        t_path = tiles_dir / tile_filename
        t_img.save(t_path, format="PNG")
        
        unique_hashes.add(t["hash"])
        tile_infos.append(TileInfo(
            index=idx,
            x=t["x"],
            y=t["y"],
            width=t["width"],
            height=t["height"],
            is_empty=t["is_empty"],
            dominant_color=t["dominant_color"],
            hash=t["hash"],
            url=f"/api/tilesets/{project_id}/tiles/{idx}.png"
        ))

    total_tiles = len(sliced_tiles)
    unique_tiles = len(unique_hashes)

    conn.execute(
        """
        INSERT INTO tilesets (id, project_id, filename, filepath, width, height, tile_width, tile_height, total_tiles, unique_tiles)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (tileset_id, project_id, file.filename, str(file_path), width, height, tile_width, tile_height, total_tiles, unique_tiles)
    )
    conn.execute("UPDATE projects SET has_tileset = 1 WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

    return TilesetResponse(
        id=tileset_id,
        project_id=project_id,
        filename=file.filename,
        width=width,
        height=height,
        tile_width=tile_width,
        tile_height=tile_height,
        total_tiles=total_tiles,
        unique_tiles=unique_tiles,
        tiles=tile_infos
    )

@router.get("/{project_id}/tiles/{tile_index}.png")
def get_tile_image(project_id: str, tile_index: int):
    tile_path = settings.UPLOAD_DIR / project_id / "tileset" / "sliced" / f"{tile_index}.png"
    if not tile_path.exists():
        raise HTTPException(status_code=404, detail="Tile image not found")
    return FileResponse(str(tile_path), media_type="image/png")
