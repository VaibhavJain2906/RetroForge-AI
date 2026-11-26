from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict

class NormalizedTileCell(BaseModel):
    x: int
    y: int
    raw_gid: int
    clean_gid: int
    local_tile_id: int
    tileset_name: Optional[str] = None
    flipped_h: bool = False
    flipped_v: bool = False
    flipped_d: bool = False
    is_empty: bool = True
    is_collidable: bool = False

class NormalizedLayer(BaseModel):
    id: int
    name: str
    elevation: float
    visible: bool = True
    opacity: float = 1.0
    width: int
    height: int
    tiles: List[NormalizedTileCell]
    grid: List[List[int]] = []

class NormalizedTilesetRef(BaseModel):
    name: str
    firstgid: int
    tile_width: int
    tile_height: int
    tile_count: Optional[int] = None
    source: Optional[str] = None

class NormalizedMap(BaseModel):
    map_width: int
    map_height: int
    tile_width: int
    tile_height: int
    format: str # 'tiled_json' or 'tmx'
    tilesets: List[NormalizedTilesetRef] = []
    layers: List[NormalizedLayer] = []
    metadata: Dict[str, Any] = {}

class MapUploadResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    format: str
    width: int
    height: int
    tile_width: int
    tile_height: int
    layers_count: int
    normalized_map: NormalizedMap
