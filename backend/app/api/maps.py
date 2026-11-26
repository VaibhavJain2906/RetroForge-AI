import uuid
import json
import shutil
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from app.config import settings
from app.database import get_db
from app.schemas.maps import MapUploadResponse, LayerInfo

router = APIRouter(prefix="/maps", tags=["maps"])

@router.post("/{project_id}/upload", response_model=MapUploadResponse)
async def upload_map(
    project_id: str,
    file: UploadFile = File(...),
    format: str = Form("tiled_json")
):
    conn = get_db()
    proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not proj:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    map_id = f"map_{uuid.uuid4().hex[:8]}"
    project_dir = settings.UPLOAD_DIR / project_id / "map"
    project_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = project_dir / file.filename
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    layers = []
    width, height = 20, 20
    tile_w, tile_h = 16, 16

    if format == "tiled_json" or file.filename.endswith(".json"):
        try:
            data = json.loads(content.decode("utf-8"))
            width = data.get("width", 20)
            height = data.get("height", 20)
            tile_w = data.get("tilewidth", 16)
            tile_h = data.get("tileheight", 16)
            
            raw_layers = data.get("layers", [])
            for i, l in enumerate(raw_layers):
                if l.get("type") == "tilelayer":
                    layers.append(LayerInfo(
                        name=l.get("name", f"layer_{i}"),
                        width=l.get("width", width),
                        height=l.get("height", height),
                        data=l.get("data", []),
                        visible=l.get("visible", True),
                        elevation=float(i)
                    ))
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=400, detail=f"Failed to parse Tiled JSON: {str(e)}")
    else:
        # Default single layer fallback
        layers.append(LayerInfo(
            name="DefaultLayer",
            width=width,
            height=height,
            data=[0] * (width * height),
            visible=True,
            elevation=0.0
        ))

    layers_json = json.dumps([l.model_dump() for l in layers])
    conn.execute(
        """
        INSERT INTO maps (id, project_id, filename, filepath, format, width, height, tile_width, tile_height, layers_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (map_id, project_id, file.filename, str(file_path), format, width, height, tile_w, tile_h, layers_json)
    )
    conn.execute("UPDATE projects SET has_map = 1 WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

    return MapUploadResponse(
        id=map_id,
        project_id=project_id,
        filename=file.filename,
        format=format,
        width=width,
        height=height,
        tile_width=tile_w,
        tile_height=tile_h,
        layers=layers
    )
