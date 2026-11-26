# RetroForge AI — REST API Specification

**Base URL:** `http://localhost:8000/api`  
**Interactive Swagger Docs:** `http://localhost:8000/docs`  
**OpenAPI JSON:** `http://localhost:8000/openapi.json`  

---

## 1. System & Health

### `GET /health`
Returns system status, environment details, and execution hardware capabilities.
- **Response `200 OK`**:
  ```json
  {
    "status": "healthy",
    "version": "1.0.0",
    "hardware": {
      "cuda_available": false,
      "device_name": "CPU",
      "python_version": "3.14.7"
    },
    "timestamp": "2026-11-26T09:10:00Z"
  }
  ```

---

## 2. Projects Management

### `GET /api/projects`
List all user projects with metadata and thumbnail previews.
- **Response `200 OK`**:
  ```json
  [
    {
      "id": "proj_9f8d1c",
      "name": "Dungeon Crawler Remake",
      "description": "16-bit retro dungeon scene to 3D",
      "created_at": "2026-11-26T09:00:00Z",
      "updated_at": "2026-11-26T09:05:00Z",
      "has_tileset": true,
      "has_map": true,
      "status": "ready"
    }
  ]
  ```

### `POST /api/projects`
Create a new project.
- **Request Body (`application/json`)**:
  ```json
  {
    "name": "Overworld Forest",
    "description": "32x32 overworld tile map"
  }
  ```
- **Response `201 Created`**: Returns project record.

### `GET /api/projects/{project_id}`
Retrieve a single project manifest, including asset associations and generation history.

### `DELETE /api/projects/{project_id}`
Delete a project and its associated files from disk.

---

## 3. Tilesets & Slicing

### `POST /api/tilesets/{project_id}/upload`
Upload a 2D tileset image (PNG format).
- **Request:** `multipart/form-data` with `file`, `tile_width` (int, default 16), `tile_height` (int, default 16).
- **Response `200 OK`**:
  ```json
  {
    "tileset_id": "ts_4a7e2b",
    "filename": "dungeon_tiles.png",
    "width": 256,
    "height": 256,
    "tile_width": 16,
    "tile_height": 16,
    "total_tiles": 256,
    "unique_tiles": 184,
    "tiles": [
      {
        "tile_index": 0,
        "x": 0,
        "y": 0,
        "is_empty": true,
        "image_url": "/api/tilesets/ts_4a7e2b/tiles/0.png"
      }
    ]
  }
  ```

### `GET /api/tilesets/{tileset_id}/tiles/{tile_index}.png`
Fetch the extracted individual tile image.

---

## 4. Map Layouts

### `POST /api/maps/{project_id}/upload`
Upload a map layout file (Tiled JSON `.json`, TMX `.tmx`, or color-coded PNG).
- **Request:** `multipart/form-data` with `file`, `format` (`tiled_json`, `tmx`, or `image_layout`).
- **Response `200 OK`**:
  ```json
  {
    "map_id": "map_3b1d9f",
    "format": "tiled_json",
    "dimensions": { "width": 30, "height": 20 },
    "tile_size": { "width": 16, "height": 16 },
    "layers": [
      {
        "name": "Ground",
        "type": "tilelayer",
        "visible": true,
        "elevation": 0.0
      },
      {
        "name": "Walls",
        "type": "tilelayer",
        "visible": true,
        "elevation": 1.0
      }
    ]
  }
  ```

---

## 5. Generation Pipeline

### `POST /api/generation/{project_id}/baseline`
Execute deterministic CPU procedural 3D generation.
- **Request Body (`application/json`)**:
  ```json
  {
    "extrusion_scale": 1.0,
    "generate_normals": true,
    "greedy_meshing": true,
    "relief_strength": 0.5
  }
  ```
- **Response `202 Accepted`**:
  ```json
  {
    "job_id": "job_base_101",
    "status": "processing",
    "stage": "normal_generation"
  }
  ```

### `POST /api/generation/{project_id}/genai`
Execute AI-enhanced stylization, depth estimation, and prop synthesis.
- **Request Body (`application/json`)**:
  ```json
  {
    "style_prompt": "16-bit retro stone, mossy dungeon, high fidelity",
    "provider": "colab_remote",
    "remote_worker_url": "https://colab-worker.example.com",
    "remote_worker_token": "secret_token",
    "denoise_strength": 0.45,
    "generate_props": true
  }
  ```
- **Response `202 Accepted`**: Returns generation job handle.

### `GET /api/generation/{project_id}/jobs/{job_id}`
Poll job progress, status, stage, logs, and completion artifact URLs.

---

## 6. Export & Evaluation

### `GET /api/export/{project_id}/glb`
Download the complete assembled 3D scene in binary GLTF format (`.glb`).

### `GET /api/evaluation/{project_id}`
Compute and retrieve comparative research metrics (Baseline vs. GenAI).
- **Response `200 OK`**:
  ```json
  {
    "project_id": "proj_9f8d1c",
    "metrics": {
      "layout_iou": 1.0,
      "ssim_texture_fidelity": 0.842,
      "ciede2000_palette_distance": 3.12,
      "polycount": 4820,
      "generation_time_seconds": 2.45
    }
  }
  ```
