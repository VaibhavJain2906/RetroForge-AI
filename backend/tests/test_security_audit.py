import io
import json
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def create_temp_project(name="Security Audit Proj"):
    res = client.post("/api/projects", json={"name": name})
    return res.json()["id"]

def test_security_malformed_png_rejection():
    """Verify that corrupt PNG byte sequences (bad header, truncated chunks) are rejected."""
    proj_id = create_temp_project()
    try:
        # Invalid PNG magic
        res_bad_magic = client.post(
            f"/api/tilesets/{proj_id}/upload",
            files={"file": ("corrupt.png", b"\x89PNG\r\n\x00\x00corrupt", "image/png")},
            data={"tile_width": 16, "tile_height": 16}
        )
        assert res_bad_magic.status_code == 400

        # Valid magic but truncated IHDR
        truncated_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        res_truncated = client.post(
            f"/api/tilesets/{proj_id}/upload",
            files={"file": ("truncated.png", truncated_png, "image/png")},
            data={"tile_width": 16, "tile_height": 16}
        )
        assert res_truncated.status_code == 400
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_security_excessive_map_dimensions_rejection():
    """Verify rejection of maps exceeding safe dimension limits (>512x512)."""
    proj_id = create_temp_project()
    try:
        huge_map = {
            "width": 10000,
            "height": 10000,
            "tilewidth": 16,
            "tileheight": 16,
            "orientation": "orthogonal",
            "layers": []
        }
        res = client.post(
            f"/api/maps/{proj_id}/upload",
            files={"file": ("huge_map.json", json.dumps(huge_map).encode("utf-8"), "application/json")},
            data={"format": "tiled_json"}
        )
        assert res.status_code == 400
        assert "exceed maximum allowed threshold" in res.json()["detail"]
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_security_tmx_xxe_and_entity_rejection():
    """Verify that TMX files with DOCTYPE or entity declarations are rejected."""
    proj_id = create_temp_project()
    try:
        unsafe_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <!DOCTYPE map [
          <!ENTITY xxe SYSTEM "file:///etc/passwd">
        ]>
        <map orientation="orthogonal" width="4" height="4" tilewidth="16" tileheight="16">
          <layer name="layer1" width="4" height="4">
            <data encoding="csv">1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1</data>
          </layer>
        </map>"""

        res = client.post(
            f"/api/maps/{proj_id}/upload",
            files={"file": ("unsafe.tmx", unsafe_xml.encode("utf-8"), "application/xml")},
            data={"format": "tmx"}
        )
        assert res.status_code == 400
        assert "entity definitions are prohibited" in res.json()["detail"].lower() or "unsafe xml" in res.json()["detail"].lower()
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_security_invalid_tile_references():
    """Verify that negative GIDs or corrupted tile arrays are rejected."""
    proj_id = create_temp_project()
    try:
        bad_map = {
            "width": 2,
            "height": 2,
            "tilewidth": 16,
            "tileheight": 16,
            "orientation": "orthogonal",
            "layers": [
                {
                    "name": "CorruptLayer",
                    "type": "tilelayer",
                    "width": 2,
                    "height": 2,
                    "data": [1, -5, 0, 2] # Invalid negative GID
                }
            ]
        }
        res = client.post(
            f"/api/maps/{proj_id}/upload",
            files={"file": ("bad_map.json", json.dumps(bad_map).encode("utf-8"), "application/json")},
            data={"format": "tiled_json"}
        )
        assert res.status_code == 400
        assert "invalid" in res.json()["detail"].lower()
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_security_nonexistent_project_cleanup():
    """Verify that deleting a non-existent project fails cleanly with 404."""
    res = client.delete("/api/projects/proj_nonexistent_999")
    assert res.status_code == 404
