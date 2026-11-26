import uuid
import json
import shutil
from fastapi import APIRouter, HTTPException, status
from typing import List
from app.config import settings
from app.database import get_db
from app.schemas.projects import ProjectCreate, ProjectUpdate, ProjectResponse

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

@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: str, payload: ProjectUpdate):
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    name = payload.name if payload.name is not None else row["name"]
    description = payload.description if payload.description is not None else row["description"]
    metadata_val = json.dumps(payload.metadata) if payload.metadata is not None else row["metadata"]

    conn.execute(
        """
        UPDATE projects
        SET name = ?, description = ?, metadata = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (name, description, metadata_val, project_id)
    )
    conn.commit()
    updated_row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    conn.close()

    return ProjectResponse(
        id=updated_row["id"],
        name=updated_row["name"],
        description=updated_row["description"],
        created_at=updated_row["created_at"],
        updated_at=updated_row["updated_at"],
        has_tileset=bool(updated_row["has_tileset"]),
        has_map=bool(updated_row["has_map"]),
        status=updated_row["status"],
        metadata=json.loads(updated_row["metadata"]) if updated_row["metadata"] else {}
    )

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str):
    conn = get_db()
    row = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Project not found")

    # Safe physical cleanup of uploaded and generated files
    upload_dir = settings.UPLOAD_DIR / project_id
    if upload_dir.exists():
        shutil.rmtree(upload_dir, ignore_errors=True)

    generated_dir = settings.GENERATED_DIR / project_id
    if generated_dir.exists():
        shutil.rmtree(generated_dir, ignore_errors=True)

    # SQLite cascade delete will remove associated records in tilesets, maps, generation_jobs, evaluations
    conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()
    return None
