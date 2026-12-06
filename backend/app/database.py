import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from app.config import settings

DB_PATH = settings.STORAGE_DIR / "retroforge.db"

def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Projects table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS projects (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        has_tileset BOOLEAN DEFAULT 0,
        has_map BOOLEAN DEFAULT 0,
        status TEXT DEFAULT 'created',
        metadata TEXT DEFAULT '{}'
    )
    """)
    
    # Tilesets table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tilesets (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        filename TEXT NOT NULL,
        filepath TEXT NOT NULL,
        width INTEGER NOT NULL,
        height INTEGER NOT NULL,
        tile_width INTEGER NOT NULL,
        tile_height INTEGER NOT NULL,
        total_tiles INTEGER NOT NULL,
        unique_tiles INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    # Map layouts table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS maps (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        filename TEXT NOT NULL,
        filepath TEXT NOT NULL,
        format TEXT NOT NULL,
        width INTEGER NOT NULL,
        height INTEGER NOT NULL,
        tile_width INTEGER NOT NULL,
        tile_height INTEGER NOT NULL,
        layers_json TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    # Generation jobs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS generation_jobs (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        mode TEXT NOT NULL, -- 'baseline' or 'genai'
        status TEXT NOT NULL, -- 'pending', 'processing', 'completed', 'failed'
        progress REAL DEFAULT 0.0,
        stage TEXT DEFAULT '',
        params_json TEXT DEFAULT '{}',
        result_json TEXT DEFAULT '{}',
        error_message TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        completed_at TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    # Evaluations table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluations (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        job_id TEXT,
        metrics_json TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    # Stage 06B: Props Asset Library table (immutable original reconstructed meshes)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS props (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        name TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'Other',
        source_type TEXT NOT NULL DEFAULT 'uploaded_png',
        source_image_path TEXT NOT NULL,
        source_image_sha256 TEXT NOT NULL,
        preprocessing_json TEXT DEFAULT '{}',
        model_id TEXT DEFAULT '',
        job_id TEXT DEFAULT '',
        mesh_path TEXT DEFAULT '',
        preview_path TEXT DEFAULT '',
        geometry_stats_json TEXT DEFAULT '{}',
        provenance TEXT NOT NULL DEFAULT 'pending_reconstruction',
        availability_status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    # Stage 06B: Scene Prop Instances (placement & transforms separate from immutable prop)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prop_instances (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        prop_id TEXT NOT NULL,
        label TEXT DEFAULT '',
        pos_x REAL DEFAULT 0.0,
        pos_y REAL DEFAULT 0.0,
        pos_z REAL DEFAULT 0.0,
        rot_x REAL DEFAULT 0.0,
        rot_y REAL DEFAULT 0.0,
        rot_z REAL DEFAULT 0.0,
        scale_x REAL DEFAULT 1.0,
        scale_y REAL DEFAULT 1.0,
        scale_z REAL DEFAULT 1.0,
        grid_x INTEGER,
        grid_y INTEGER,
        ground_aligned BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (prop_id) REFERENCES props(id) ON DELETE CASCADE
    )
    """)

    # Stage 07: Derived prop mesh variants (render_ready normals + QEM LODs)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prop_variants (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        prop_id TEXT NOT NULL,
        variant_name TEXT NOT NULL,
        target_triangles INTEGER DEFAULT 0,
        achieved_triangles INTEGER NOT NULL,
        achieved_vertices INTEGER NOT NULL,
        file_size_bytes INTEGER NOT NULL,
        runtime_ms REAL DEFAULT 0.0,
        algorithm TEXT NOT NULL,
        has_vertex_colors BOOLEAN DEFAULT 0,
        has_normals BOOLEAN DEFAULT 0,
        bbox_deviation REAL DEFAULT 0.0,
        mesh_path TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (prop_id) REFERENCES props(id) ON DELETE CASCADE
    )
    """)

    # Stage 07: Explicit Scene Configuration (decoupled base-color, normal, prop variants)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS scene_configs (
        project_id TEXT PRIMARY KEY,
        base_color_source TEXT NOT NULL DEFAULT 'original_tileset',
        normal_source TEXT NOT NULL DEFAULT 'sobel_pseudo_relief',
        prop_variants_json TEXT DEFAULT '{}',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    # Stage 07: Research Provenance Registry
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS experiment_records (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL,
        job_id TEXT DEFAULT '',
        experiment_type TEXT NOT NULL,
        input_hash TEXT DEFAULT '',
        output_hash TEXT DEFAULT '',
        model_id TEXT DEFAULT '',
        model_revision TEXT DEFAULT '',
        dependencies_json TEXT DEFAULT '{}',
        hardware_json TEXT DEFAULT '{}',
        config_json TEXT DEFAULT '{}',
        metrics_json TEXT DEFAULT '{}',
        runtime_seconds REAL DEFAULT 0.0,
        artifact_paths_json TEXT DEFAULT '[]',
        provenance TEXT NOT NULL,
        limitations TEXT DEFAULT '',
        is_historical BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()
