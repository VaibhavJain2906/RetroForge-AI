from pydantic import BaseModel
from typing import List, Optional, Any, Dict

class LayerInfo(BaseModel):
    name: str
    width: int
    height: int
    data: List[int]
    visible: bool = True
    elevation: float = 0.0

class MapUploadResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    format: str
    width: int
    height: int
    tile_width: int
    tile_height: int
    layers: List[LayerInfo]
