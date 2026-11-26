# RetroForge AI — REST API Specification

**Base URL:** `http://127.0.0.1:8000/api`  
**Interactive Swagger Docs:** `http://127.0.0.1:8000/docs`  
**OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`  

---

## 1. System & Health

### `GET /health`
Returns system status, service name, version, and hardware capabilities.
- **Response `200 OK`**:
  ```json
  {
    "status": "healthy",
    "service": "RetroForge AI Backend",
    "version": "0.1.0",
    "hardware": {
      "cuda_available": false,
      "device": "cpu",
      "python_version": "3.14.7"
    },
    "timestamp": "2026-11-26T09:30:00Z"
  }
  ```

---

## 2. Projects Management

### `GET /api/projects`
List all user projects with metadata and status.
- **Response `200 OK`**: Array of `ProjectResponse` objects.

### `POST /api/projects`
Create a new project.
- **Request Body (`application/json`)**:
  ```json
  {
    "name": "Dungeon Crawler Remake",
    "description": "16-bit retro dungeon scene to 3D"
  }
  ```
- **Response `201 Created`**: Returns created `ProjectResponse`.

### `GET /api/projects/{project_id}`
Retrieve a single project manifest.

### `DELETE /api/projects/{project_id}`
Delete a project and its associated files from disk.
- **Response `204 No Content`**.

---

## 3. Tilesets & Slicing

### `POST /api/tilesets/{project_id}/upload`
Upload a 2D tileset image (PNG format), perform alpha validation, and slice into discrete tiles.
- **Request:** `multipart/form-data` with `file`, `tile_width` (int, default 16), `tile_height` (int, default 16).
- **Response `200 OK`**: `TilesetResponse` containing dimensions, unique tile count, and tile metadata list.

### `GET /api/tilesets/{project_id}/tiles/{tile_index}.png`
Retrieve individual sliced tile PNG asset.

---

## 4. Map Layouts

### `POST /api/maps/{project_id}/upload`
Upload a map layout file (Tiled JSON `.json`, TMX `.tmx`, or image layout).
- **Request:** `multipart/form-data` with `file`, `format` (`tiled_json`, `tmx`, or `image_layout`).
- **Response `200 OK`**: `MapUploadResponse` with layer dimensions and elevations.

---

## 5. Generation Pipeline & Job Bundles

### `POST /api/generation/{project_id}/baseline`
Execute deterministic CPU procedural 3D generation. Synthesizes textured GLTF 2.0 with embedded PNG texture atlas, Sobel tangent-space pseudo-relief normal maps, and hidden-face culling geometry optimization.
- **Request Body (`application/json`)**:
  ```json
  {
    "extrusion_scale": 1.0,
    "generate_normals": true,
    "relief_strength": 1.0,
    "greedy_meshing": true
  }
  ```
- **Response `200 OK`**: `JobResponse` object with job handle and initial status.

### `GET /api/generation/{project_id}/jobs/{job_id}`
Poll job progress, stage, completion status, output artifact URLs, and empirical geometry statistics (`triangle_count`, `vertex_count`, `glb_size_bytes`, `duration_ms`).

### `GET /api/generation/{project_id}/glb`
Download the generated scene binary (`.glb`) compliant with the GLTF 2.0 specification, with embedded textures and PBR materials.

### `POST /api/generation/{project_id}/bundle/export` [Planned - Phase 3]
Export a portable `.rfjob.zip` bundle containing `manifest.json`, input images, and SHA-256 hashes for execution on Colab/Kaggle.

### `POST /api/generation/{project_id}/bundle/import` [Planned - Phase 3]
Upload and cryptographically validate a result bundle (`.zip`) produced by remote GPU execution.

---

## 6. Evaluation & Research Telemetry

### `GET /api/evaluation/{project_id}`
Compute and retrieve empirical comparative research metrics.
- **Response `200 OK`**:
  ```json
  {
    "id": "eval_01a2b3",
    "project_id": "proj_9f8d1c",
    "metrics": {
      "layout_iou": 1.0,
      "ssim_texture_fidelity": 0.884,
      "ciede2000_palette_distance": 2.85,
      "polycount": 1200,
      "generation_time_seconds": 0.42
    },
    "created_at": "2026-11-26T09:30:00Z"
  }
  ```
