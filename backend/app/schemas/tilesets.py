from pydantic import BaseModel, Field
from typing import List, Optional

class TileInfo(BaseModel):
    index: int
    x: int
    y: int
    width: int
    height: int
    is_empty: bool
    transparency_ratio: float = 0.0
    dominant_color: Optional[str] = None
    hash: str
    url: str

class TilesetResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    width: int
    height: int
    tile_width: int
    tile_height: int
    margin: int = 0
    spacing: int = 0
    total_tiles: int
    unique_tiles: int
    tiles: List[TileInfo]
