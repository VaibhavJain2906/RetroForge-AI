import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.core.map_parser import TiledMapParser

client = TestClient(app)
FIXTURES_DIR = Path(__file__).parent / "fixtures"

def create_temp_project(name="Map Parser Test"):
    res = client.post("/api/projects", json={"name": name})
    return res.json()["id"]

def test_tiled_json_parsing_and_flip_flag_resolution():
    """Verify Tiled JSON parsing, layer ordering, and 32-bit GID flip bitmasking."""
    fixture_path = FIXTURES_DIR / "sample_dungeon.json"
    content = fixture_path.read_text(encoding="utf-8")

    normalized = TiledMapParser.parse_json(content)
    assert normalized.map_width == 4
    assert normalized.map_height == 4
    assert normalized.tile_width == 16
    assert normalized.tile_height == 16
    assert len(normalized.layers) == 2

    # Check Layer 1 (Ground)
    ground = normalized.layers[0]
    assert ground.name == "GroundLayer"
    assert ground.grid[1][1] == 2  # clean gid
    assert ground.tiles[5].clean_gid == 2
    assert not ground.tiles[5].is_empty

    # Check Layer 2 (Flipped Props)
    props = normalized.layers[1]
    assert props.name == "PropsLayer"

    # In fixture: cell (1, 1) has raw GID 2147483651 (0x80000003 -> flipped horizontally, clean GID 3)
    flipped_h_cell = props.tiles[5]  # index 5 = x:1, y:1
    assert flipped_h_cell.raw_gid == 2147483651
    assert flipped_h_cell.clean_gid == 3
    assert flipped_h_cell.flipped_h is True
    assert flipped_h_cell.flipped_v is False

    # In fixture: cell (2, 2) has raw GID 1073741828 (0x40000004 -> flipped vertically, clean GID 4)
    flipped_v_cell = props.tiles[10] # index 10 = x:2, y:2
    assert flipped_v_cell.raw_gid == 1073741828
    assert flipped_v_cell.clean_gid == 4
    assert flipped_v_cell.flipped_v is True
    assert flipped_v_cell.flipped_h is False

def test_tmx_xml_parsing_and_resolution():
    """Verify Tiled TMX XML map format parsing and normalization."""
    fixture_path = FIXTURES_DIR / "sample_dungeon.tmx"
    content = fixture_path.read_text(encoding="utf-8")

    normalized = TiledMapParser.parse_tmx(content)
    assert normalized.map_width == 4
    assert normalized.map_height == 4
    assert normalized.format == "tmx"
    assert len(normalized.layers) == 2
    assert normalized.layers[0].name == "GroundLayer"
    assert normalized.layers[1].name == "FlippedProps"
    assert normalized.layers[1].tiles[5].clean_gid == 3
    assert normalized.layers[1].tiles[5].flipped_h is True

def test_explicit_rejection_of_isometric_maps():
    """Verify that non-orthogonal (isometric) maps are explicitly rejected with informative error."""
    fixture_path = FIXTURES_DIR / "invalid_isometric.json"
    content = fixture_path.read_text(encoding="utf-8")

    proj_id = create_temp_project()
    try:
        res = client.post(
            f"/api/maps/{proj_id}/upload",
            files={"file": ("invalid_isometric.json", content.encode("utf-8"), "application/json")},
            data={"format": "tiled_json"}
        )
        assert res.status_code == 400
        detail = res.json()["detail"].lower()
        assert "orthogonal" in detail
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_explicit_rejection_of_infinite_maps():
    """Verify that infinite chunked maps are explicitly rejected."""
    fixture_path = FIXTURES_DIR / "invalid_infinite.json"
    content = fixture_path.read_text(encoding="utf-8")

    proj_id = create_temp_project()
    try:
        res = client.post(
            f"/api/maps/{proj_id}/upload",
            files={"file": ("invalid_infinite.json", content.encode("utf-8"), "application/json")},
            data={"format": "tiled_json"}
        )
        assert res.status_code == 400
        detail = res.json()["detail"].lower()
        assert "infinite" in detail
    finally:
        client.delete(f"/api/projects/{proj_id}")
