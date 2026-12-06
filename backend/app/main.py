import sys
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.api import projects, tilesets, maps, generation, evaluation, genai, depth, props, stage07

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database tables
    init_db()
    yield
    # Shutdown

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="GenAI-Driven 3D Asset Generation for Retro Game Environments",
    lifespan=lifespan
)

# Cross-Origin Resource Sharing (CORS) for local Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health & diagnostic check
@app.get("/health", tags=["system"])
@app.get("/api/health", tags=["system"])
def health_check():
    cuda_available = False
    try:
        import torch
        cuda_available = torch.cuda.is_available()
    except ImportError:
        pass

    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "hardware": {
            "cuda_available": cuda_available,
            "device": "cuda" if cuda_available else "cpu",
            "python_version": sys.version.split()[0]
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

# Include API Routers
app.include_router(projects.router, prefix=settings.API_V1_STR)
app.include_router(tilesets.router, prefix=settings.API_V1_STR)
app.include_router(maps.router, prefix=settings.API_V1_STR)
app.include_router(generation.router, prefix=settings.API_V1_STR)
app.include_router(evaluation.router, prefix=settings.API_V1_STR)
app.include_router(genai.router, prefix=settings.API_V1_STR)
app.include_router(depth.router, prefix=settings.API_V1_STR)
app.include_router(props.router, prefix=settings.API_V1_STR)
app.include_router(stage07.router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {
        "message": "Welcome to RetroForge AI Backend API",
        "docs_url": "/docs",
        "health_url": "/health"
    }
