"""ReturnIQ FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.api import analytics, auth, cases, complaints, demo, orders, policies
from app.config import settings
from data.seed_demo_data import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema and idempotently seed synthetic demo data on startup."""
    seed_database(reset=False)
    yield


app = FastAPI(
    title="ReturnIQ API",
    description="AI-assisted returns, complaints, and loss-management API for small e-commerce sellers.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(orders.router)
app.include_router(complaints.router)
app.include_router(cases.router)
app.include_router(policies.router)
app.include_router(analytics.router)
app.include_router(demo.router)


@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok", "service": "ReturnIQ", "bedrock_configured": bool(settings.bedrock_model_id), "s3_configured": bool(settings.s3_bucket)}


# Serve built React frontend if present (enables single-command demo startup)
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
