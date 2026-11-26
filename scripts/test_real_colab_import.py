import requests
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"
PROJECT_ID = "proj_c75d3c5b"
BUNDLE_PATH = Path("notebooks/result_bundle_rfjob_ebf23c1e.zip")

print("=== Testing Real Colab Result Bundle Import ===")
assert BUNDLE_PATH.exists(), f"Bundle missing at {BUNDLE_PATH}"

# Check project exists
res = requests.get(f"{BASE_URL}/api/projects/{PROJECT_ID}")
print(f"Project status: {res.status_code}")
assert res.status_code == 200, res.text

# Upload bundle
with open(BUNDLE_PATH, "rb") as f:
    files = {"file": (BUNDLE_PATH.name, f, "application/zip")}
    res_import = requests.post(f"{BASE_URL}/api/genai/{PROJECT_ID}/import-bundle", files=files)

print(f"Import response code: {res_import.status_code}")
print("Import payload:")
print(json.dumps(res_import.json(), indent=2))
assert res_import.status_code == 200, res_import.text
resp_data = res_import.json()
assert resp_data["success"] is True
assert resp_data["source_project_id"] == "sample_crypt_proj"
assert resp_data["target_project_id"] == PROJECT_ID
assert resp_data["reassociated"] is True
assert resp_data["hardware"]["gpu_model"] == "Tesla T4"
assert resp_data["hardware"]["device"] == "cuda"

# Check AI-enhanced GLB download
res_glb = requests.get(f"{BASE_URL}/api/genai/{PROJECT_ID}/ai-glb")
print(f"AI-Enhanced GLB Status: {res_glb.status_code}, Length: {len(res_glb.content):,} bytes")
assert res_glb.status_code == 200
assert res_glb.content[:4] == b"glTF"

# Check AI texture download
res_tex = requests.get(f"{BASE_URL}/api/genai/{PROJECT_ID}/ai-texture")
print(f"AI-Enhanced Texture Status: {res_tex.status_code}, Length: {len(res_tex.content):,} bytes")
assert res_tex.status_code == 200
assert res_tex.content[:8] == b"\x89PNG\r\n\x1a\n"

print("\n=== REAL COLAB RESULT BUNDLE SUCCESSFULLY IMPORTED AND VERIFIED! ===")
