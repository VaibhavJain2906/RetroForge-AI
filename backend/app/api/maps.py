import uuid
import json
import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, status
from app.config import settings
from app.database import get_db
from app.core.map_parser import TiledMapParser
from app.core.storage_paths import to_storage_relative
from app.schemas.maps import MapUploadResponse, NormalizedMap

router = APIRouter(prefix="/maps", tags=["maps"])

@router.post("/{project_id}/upload", response_model=MapUploadResponse)
async def upload_map(
    project_id: str,
    file: UploadFile = File(...),
    format: str = Form("auto")
):
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")

    filename = Path(file.filename or "map.json").name
    content_bytes = await file.read()
    if len(content_bytes) == 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Uploaded map file is empty")

    try:
        content_text = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        conn.close()
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded text (JSON or TMX XML)")

    # Detect format if auto
    effective_format = format.lower()
    if effective_format == "auto":
        if filename.endswith(".tmx") or content_text.strip().startswith("<?xml") or content_text.strip().startswith("<map"):
            effective_format = "tmx"
        else:
            effective_format = "tiled_json"

    # Parse and validate with TiledMapParser
    try:
        if effective_format == "tmx":
            normalized_map = TiledMapParser.parse_tmx(content_text)
        elif effective_format == "tiled_json" or effective_format == "json":
            normalized_map = TiledMapParser.parse_json(content_text)
        else:
            conn.close()
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported map format '{format}'. Supported formats: 'tiled_json', 'tmx'."
            )
    except ValueError as ve:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Map validation error: {str(ve)}")

    # Safe filesystem persistence
    map_id = f"map_{uuid.uuid4().hex[:8]}"
    project_dir = settings.UPLOAD_DIR / project_id / "map"
    project_dir.mkdir(parents=True, exist_ok=True)

    file_path = project_dir / filename
    with open(file_path, "wb") as f:
        f.write(content_bytes)

    # Store normalized JSON in DB
    normalized_json = normalized_map.model_dump_json()

    conn.execute("DELETE FROM maps WHERE project_id = ?", (project_id,))
    conn.execute(
        """
        INSERT INTO maps (id, project_id, filename, filepath, format, width, height, tile_width, tile_height, layers_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            map_id,
            project_id,
            filename,
            to_storage_relative(file_path),
            normalized_map.format,
            normalized_map.map_width,
            normalized_map.map_height,
            normalized_map.tile_width,
            normalized_map.tile_height,
            normalized_json
        )
    )
    conn.execute("UPDATE projects SET has_map = 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

    return MapUploadResponse(
        id=map_id,
        project_id=project_id,
        filename=filename,
        format=normalized_map.format,
        width=normalized_map.map_width,
        height=normalized_map.map_height,
        tile_width=normalized_map.tile_width,
        tile_height=normalized_map.tile_height,
        layers_count=len(normalized_map.layers),
        normalized_map=normalized_map
    )

@router.get("/{project_id}", response_model=MapUploadResponse)
def get_project_map(project_id: str):
    """Retrieves current normalized map representation for a project."""
    conn = get_db()
    row = conn.execute("SELECT * FROM maps WHERE project_id = ?", (project_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No map layout uploaded for this project")

    normalized_map = NormalizedMap.model_validate_json(row["layers_json"])

    return MapUploadResponse(
        id=row["id"],
        project_id=row["project_id"],
        filename=row["filename"],
        format=row["format"],
        width=row["width"],
        height=row["height"],
        tile_width=row["tile_width"],
        tile_height=row["tile_height"],
        layers_count=len(normalized_map.layers),
        normalized_map=normalized_map
    )
