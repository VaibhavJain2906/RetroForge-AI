from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(default="", max_length=500)

class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    created_at: str
    updated_at: str
    has_tileset: bool
    has_map: bool
    status: str
    metadata: Dict[str, Any] = {}
