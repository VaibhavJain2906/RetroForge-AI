import uuid
import json
from fastapi import APIRouter, HTTPException, status
from typing import List
from app.database import get_db
from app.schemas.projects import ProjectCreate, ProjectResponse

router = APIRouter(prefix="/projects", tags=["projects"])

@router.get("", response_model=List[ProjectResponse])
def list_projects():
    conn = get_db()
    rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    conn.close()
    
    projects = []
    for r in rows:
        projects.append(ProjectResponse(
            id=r["id"],
            name=r["name"],
            description=r["description"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
            has_tileset=bool(r["has_tileset"]),
            has_map=bool(r["has_map"]),
            status=r["status"],
            metadata=json.loads(r["metadata"]) if r["metadata"] else {}
        ))
    return projects

@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate):
    proj_id = f"proj_{uuid.uuid4().hex[:8]}"
    conn = get_db()
    conn.execute(
        "INSERT INTO projects (id, name, description, status) VALUES (?, ?, ?, ?)",
        (proj_id, payload.name, payload.description, "created")
    )
    conn.commit()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (proj_id,)).fetchone()
    conn.close()

    return ProjectResponse(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        has_tileset=bool(row["has_tileset"]),
        has_map=bool(row["has_map"]),
        status=row["status"],
        metadata={}
    )

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")

    return ProjectResponse(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        has_tileset=bool(row["has_tileset"]),
        has_map=bool(row["has_map"]),
        status=row["status"],
        metadata=json.loads(row["metadata"]) if row["metadata"] else {}
    )

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()
    return None
