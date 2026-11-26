import io
import json
import struct
import numpy as np
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.core.map_parser import TiledMapParser
from app.schemas.maps import NormalizedMap

client = TestClient(app)
FIXTURES_DIR = Path(__file__).parent / "fixtures"

def parse_glb_mesh_data(glb_bytes: bytes):
    """Parses binary GLB and extracts vertex positions and bounding boxes."""
    magic, version, length = struct.unpack("<4sII", glb_bytes[:12])
    assert magic == b"glTF"
    assert version == 2

    # JSON chunk
    json_len, json_type = struct.unpack("<II", glb_bytes[12:20])
    assert json_type == 0x4E4F534A
    json_bytes = glb_bytes[20:20 + json_len]
    gltf = json.loads(json_bytes.decode("utf-8"))

    # BIN chunk
    bin_offset = 20 + json_len
    bin_len, bin_type = struct.unpack("<II", glb_bytes[bin_offset:bin_offset + 8])
    assert bin_type == 0x004E4942
    bin_data = glb_bytes[bin_offset + 8:bin_offset + 8 + bin_len]

    # Position accessor is typically accessor index 1
    pos_accessor = gltf["accessors"][1]
    bv_idx = pos_accessor["bufferView"]
    bv = gltf["bufferViews"][bv_idx]
    byte_offset = bv.get("byteOffset", 0)
    byte_length = bv["byteLength"]

    positions = np.frombuffer(
        bin_data[byte_offset:byte_offset + byte_length],
        dtype="<f4"
    ).reshape((-1, 3))

    return gltf, positions, pos_accessor.get("min"), pos_accessor.get("max")

def test_map_to_geometry_correspondence():
    """Verify that an asymmetric Tiled map generates a GLB matching exact spatial coordinates."""
    fixture_path = FIXTURES_DIR / "asymmetric_test_map.json"
    content = fixture_path.read_text(encoding="utf-8")

    # 1. Create project & upload asymmetric map
    res_proj = client.post("/api/projects", json={"name": "Asymmetric Geometry Verification"})
    assert res_proj.status_code == 201
    proj_id = res_proj.json()["id"]

    try:
        res_map = client.post(
            f"/api/maps/{proj_id}/upload",
            files={"file": ("asymmetric_test_map.json", content.encode("utf-8"), "application/json")},
            data={"format": "tiled_json"}
        )
        assert res_map.status_code == 200
        map_resp = res_map.json()
        assert map_resp["width"] == 6
        assert map_resp["height"] == 5

        # 2. Trigger baseline generation
        res_gen = client.post(f"/api/generation/{proj_id}/baseline", json={
            "extrusion_scale": 1.0,
            "relief_strength": 1.0,
            "generate_normals": True,
            "greedy_meshing": False
        })
        assert res_gen.status_code == 200

        # Wait for generation to write GLB
        import time
        job_id = res_gen.json()["id"]
        for _ in range(20):
            res_status = client.get(f"/api/generation/{proj_id}/jobs/{job_id}")
            if res_status.json()["status"] == "completed":
                break
            time.sleep(0.1)

        # 3. Download and inspect GLB
        res_glb = client.get(f"/api/generation/{proj_id}/glb")
        assert res_glb.status_code == 200
        glb_bytes = res_glb.content
        assert len(glb_bytes) > 1000

        gltf, positions, min_bound, max_bound = parse_glb_mesh_data(glb_bytes)

        # 4. Assert coordinate bounds align with 6x5 map:
        # X spans 0.0 to 6.0
        assert min_bound[0] == 0.0
        assert max_bound[0] == 6.0

        # Z (depth, corresponding to 2D Y) spans 0.0 to 5.0
        assert min_bound[2] == 0.0
        assert max_bound[2] == 5.0

        # Y (height/elevation) spans 0.0 up to 2.0 (layer 2 elevation 1.0 + block height 1.0)
        assert min_bound[1] == 0.0
        assert max_bound[1] == 2.0

        # 5. Assert Empty Cells:
        # In GroundLayer, (x=2, y=0) is empty (data=0) and not on elevated layer.
        # Check that no vertex sits at x in [2.0, 3.0] with z in [0.0, 1.0] at y >= 0.5
        empty_cell_verts = positions[
            (positions[:, 0] > 2.01) & (positions[:, 0] < 2.99) &
            (positions[:, 2] > 0.01) & (positions[:, 2] < 0.99)
        ]
        assert len(empty_cell_verts) == 0, f"Expected cell (2,0) to have no geometry, got: {empty_cell_verts}"

        # 6. Assert Occupied Cells:
        # GroundLayer has a block at (x=0, y=0). Check geometry exists in [0.0, 1.0] x [0.0, 1.0]
        occupied_verts = positions[
            (positions[:, 0] >= 0.0) & (positions[:, 0] <= 1.0) &
            (positions[:, 2] >= 0.0) & (positions[:, 2] <= 1.0)
        ]
        assert len(occupied_verts) > 0, "Expected block at (0,0)"

    finally:
        client.delete(f"/api/projects/{proj_id}")

def test_tile_transformation_flags_preservation():
    """Verify that horizontal, vertical, diagonal, and combined Tiled flip flags are correctly decoded and preserved."""
    fixture_path = FIXTURES_DIR / "asymmetric_test_map.json"
    content = fixture_path.read_text(encoding="utf-8")
    norm_map = TiledMapParser.parse_json(content)

    transform_layer = norm_map.layers[2]
    assert transform_layer.name == "TransformFlagsLayer"

    # Row 0, col 1: GID 2147483649 (0x80000001 -> H-flip)
    c_h = transform_layer.tiles[1]
    assert c_h.clean_gid == 1
    assert c_h.flipped_h is True
    assert c_h.flipped_v is False
    assert c_h.flipped_d is False

    # Row 0, col 3: GID 1073741825 (0x40000001 -> V-flip)
    c_v = transform_layer.tiles[3]
    assert c_v.clean_gid == 1
    assert c_v.flipped_h is False
    assert c_v.flipped_v is True
    assert c_v.flipped_d is False

    # Row 0, col 5: GID 536870913 (0x20000001 -> D-flip)
    c_d = transform_layer.tiles[5]
    assert c_d.clean_gid == 1
    assert c_d.flipped_h is False
    assert c_d.flipped_v is False
    assert c_d.flipped_d is True

    # Row 2, col 2: GID 3221225473 (0xC0000001 -> H + V flip)
    c_hv = transform_layer.tiles[14]
    assert c_hv.clean_gid == 1
    assert c_hv.flipped_h is True
    assert c_hv.flipped_v is True
    assert c_hv.flipped_d is False

    # Row 2, col 4: GID 3758096385 (0xE0000001 -> H + V + D flip)
    c_hvd = transform_layer.tiles[16]
    assert c_hvd.clean_gid == 1
    assert c_hvd.flipped_h is True
    assert c_hvd.flipped_v is True
    assert c_hvd.flipped_d is True

    # Verify transformation metadata notice
    metadata = norm_map.metadata
    assert "transformations" in metadata
    assert metadata["transformations"]["preserved_in_metadata"] is True
    assert metadata["transformations"]["geometry_uv_transforms_applied"] is False
