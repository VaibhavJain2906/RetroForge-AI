import io
from PIL import Image
import numpy as np
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def create_temp_project(name="Tileset Security Test"):
    res = client.post("/api/projects", json={"name": name})
    return res.json()["id"]

def test_secure_tileset_upload_with_margin_and_spacing():
    """Verify that tileset upload supports configurable margin and spacing and slices correctly."""
    proj_id = create_temp_project()
    try:
        # Create 36x36 image with 2px margin, 2px spacing, and 2x2 grid of 15x15 tiles:
        # Total w = margin(2) + tile(15) + spacing(2) + tile(15) + margin(2) = 36px
        img_arr = np.zeros((36, 36, 4), dtype=np.uint8)
        img_arr[2:17, 2:17] = [255, 0, 0, 255]     # Tile 0: red
        img_arr[2:17, 19:34] = [0, 255, 0, 255]    # Tile 1: green
        img_arr[19:34, 2:17] = [0, 0, 255, 255]    # Tile 2: blue
        img_arr[19:34, 19:34] = [255, 255, 0, 255] # Tile 3: yellow

        img = Image.fromarray(img_arr, mode="RGBA")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        res = client.post(
            f"/api/tilesets/{proj_id}/upload",
            files={"file": ("tileset_spaced.png", buf, "image/png")},
            data={"tile_width": 15, "tile_height": 15, "margin": 2, "spacing": 2}
        )
        assert res.status_code == 200
        data = res.json()
        assert data["total_tiles"] == 4
        assert data["unique_tiles"] == 4
        assert data["margin"] == 2
        assert data["spacing"] == 2
        assert data["tiles"][0]["x"] == 2
        assert data["tiles"][0]["y"] == 2
        assert data["tiles"][1]["x"] == 19
        assert data["tiles"][1]["y"] == 2
        assert data["tiles"][2]["x"] == 2
        assert data["tiles"][2]["y"] == 19
        assert data["tiles"][3]["x"] == 19
        assert data["tiles"][3]["y"] == 19
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_tileset_rejects_invalid_magic_bytes():
    """Verify rejection of fake PNG files (e.g. text/exe renamed to .png)."""
    proj_id = create_temp_project()
    try:
        fake_content = b"THIS IS NOT A VALID PNG HEADER CONTENT"
        res = client.post(
            f"/api/tilesets/{proj_id}/upload",
            files={"file": ("malicious.png", io.BytesIO(fake_content), "image/png")},
            data={"tile_width": 16, "tile_height": 16}
        )
        assert res.status_code == 400
        assert "magic bytes" in res.json()["detail"].lower() or "signature" in res.json()["detail"].lower()
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_tileset_rejects_negative_or_zero_dimensions():
    """Verify rejection of zero or negative dimensions/margins."""
    proj_id = create_temp_project()
    try:
        # Create minimal 16x16 PNG
        img = Image.new("RGBA", (16, 16), (255, 0, 0, 255))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        res = client.post(
            f"/api/tilesets/{proj_id}/upload",
            files={"file": ("valid.png", buf, "image/png")},
            data={"tile_width": 0, "tile_height": 16}
        )
        assert res.status_code == 400
    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_tileset_path_traversal_sanitization():
    """Verify that dangerous directory traversal filenames are safely sanitized."""
    proj_id = create_temp_project()
    try:
        img = Image.new("RGBA", (16, 16), (100, 100, 100, 255))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        res = client.post(
            f"/api/tilesets/{proj_id}/upload",
            files={"file": ("../../../../etc/passwd.png", buf, "image/png")},
            data={"tile_width": 16, "tile_height": 16}
        )
        assert res.status_code == 200
        saved_filename = res.json()["filename"]
        assert ".." not in saved_filename
        assert "/" not in saved_filename
        assert "\\" not in saved_filename
    finally:
        client.delete(f"/api/projects/{proj_id}")
