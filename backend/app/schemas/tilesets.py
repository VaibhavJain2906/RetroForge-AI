from pydantic import BaseModel
from typing import List, Optional

class TileInfo(BaseModel):
    index: int
    x: int
    y: int
    width: int
    height: int
    is_empty: bool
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
    total_tiles: int
    unique_tiles: int
    tiles: List[TileInfo]
