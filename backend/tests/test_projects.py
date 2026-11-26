from app.database import init_db
from app.api.projects import create_project, get_project, list_projects, delete_project
from app.schemas.projects import ProjectCreate

def test_project_crud_lifecycle():
    init_db()
    
    # 1. Create Project
    payload = ProjectCreate(
        name="Dungeon Test Level",
        description="Procedural test environment"
    )
    created = create_project(payload)
    assert created.name == "Dungeon Test Level"
    assert created.id.startswith("proj_")
    assert created.has_tileset is False
    assert created.has_map is False

    # 2. Get Single Project
    fetched = get_project(created.id)
    assert fetched.id == created.id
    assert fetched.name == "Dungeon Test Level"

    # 3. List Projects
    projects = list_projects()
    assert any(p.id == created.id for p in projects)

    # 4. Delete Project
    delete_project(created.id)
    projects_after = list_projects()
    assert not any(p.id == created.id for p in projects_after)
