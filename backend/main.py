"""
Guam Health Mapper — FastAPI Backend
Serves provider data from SQLite as JSON endpoints.
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import sqlite3, os
from typing import Optional

app = FastAPI(title="Guam Health Mapper API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

DB_PATH = os.path.join(os.path.dirname(__file__), "../data.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def row_to_dict(row):
    return dict(row)

# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/api/providers")
def get_providers(
    board: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    village: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
):
    """List providers with optional filters. Returns paginated results + total count."""
    conn = get_db()
    where = []
    params = []

    if board:
        where.append("board_code = ?")
        params.append(board.upper())
    if status:
        where.append("LOWER(license_status) = LOWER(?)")
        params.append(status)
    if village:
        where.append("LOWER(village) LIKE LOWER(?)")
        params.append(f"%{village}%")
    if q:
        where.append("(LOWER(name) LIKE LOWER(?) OR LOWER(specialty) LIKE LOWER(?) OR LOWER(license_number) LIKE LOWER(?))")
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

    clause = ("WHERE " + " AND ".join(where)) if where else ""
    total = conn.execute(f"SELECT COUNT(*) FROM providers {clause}", params).fetchone()[0]
    offset = (page - 1) * limit
    rows = conn.execute(
        f"SELECT * FROM providers {clause} ORDER BY name LIMIT ? OFFSET ?",
        params + [limit, offset]
    ).fetchall()
    conn.close()

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "results": [row_to_dict(r) for r in rows]
    }

@app.get("/api/providers/geo")
def get_providers_geo(
    board: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    village: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
):
    """GeoJSON FeatureCollection for Leaflet map — returns ALL matching providers (no pagination)."""
    conn = get_db()
    where = []
    params = []

    if board:
        where.append("board_code = ?")
        params.append(board.upper())
    if status:
        where.append("LOWER(license_status) = LOWER(?)")
        params.append(status)
    if village:
        where.append("LOWER(village) LIKE LOWER(?)")
        params.append(f"%{village}%")
    if q:
        where.append("(LOWER(name) LIKE LOWER(?) OR LOWER(specialty) LIKE LOWER(?) OR LOWER(license_number) LIKE LOWER(?))")
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

    clause = ("WHERE " + " AND ".join(where)) if where else ""
    rows = conn.execute(
        f"SELECT * FROM providers {clause} ORDER BY name LIMIT 5000",
        params
    ).fetchall()
    conn.close()

    features = []
    for r in rows:
        d = row_to_dict(r)
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [d["longitude"], d["latitude"]]},
            "properties": {k: v for k, v in d.items() if k not in ("latitude", "longitude")}
        })
    return {"type": "FeatureCollection", "features": features}

@app.get("/api/stats")
def get_stats():
    """Aggregate counts for dashboard KPIs."""
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0]
    active = conn.execute("SELECT COUNT(*) FROM providers WHERE LOWER(license_status) = 'valid'").fetchone()[0]

    boards = conn.execute(
        "SELECT board_code, board_name, COUNT(*) as count FROM providers GROUP BY board_code ORDER BY count DESC"
    ).fetchall()

    villages = conn.execute(
        "SELECT village, COUNT(*) as count FROM providers GROUP BY village ORDER BY count DESC LIMIT 10"
    ).fetchall()

    statuses = conn.execute(
        "SELECT license_status, COUNT(*) as count FROM providers GROUP BY license_status"
    ).fetchall()

    conn.close()
    return {
        "total_providers": total,
        "active_providers": active,
        "boards": [dict(r) for r in boards],
        "top_villages": [dict(r) for r in villages],
        "by_status": [dict(r) for r in statuses],
    }

@app.get("/api/boards")
def get_boards():
    conn = get_db()
    rows = conn.execute(
        "SELECT DISTINCT board_code, board_name FROM providers ORDER BY board_name"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/villages")
def get_villages():
    conn = get_db()
    rows = conn.execute(
        "SELECT DISTINCT village FROM providers WHERE village != '' ORDER BY village"
    ).fetchall()
    conn.close()
    return [r["village"] for r in rows]

@app.get("/api/providers/{provider_id}")
def get_provider(provider_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM providers WHERE id = ?", (provider_id,)).fetchone()
    conn.close()
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Provider not found")
    return row_to_dict(row)

# Serve frontend static files — must be last, after all API routes
frontend_path = os.path.join(os.path.dirname(__file__), "../frontend")
if os.path.exists(frontend_path):
    from starlette.responses import FileResponse
    from starlette.routing import Mount
    
    @app.get("/", include_in_schema=False)
    async def serve_index():
        return FileResponse(os.path.join(frontend_path, "index.html"))
    
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_static(full_path: str):
        # Path traversal guard: resolve and confirm file stays inside frontend/
        safe_root = os.path.realpath(frontend_path)
        requested = os.path.realpath(os.path.join(frontend_path, full_path))
        if requested.startswith(safe_root + os.sep) and os.path.isfile(requested):
            return FileResponse(requested)
        return FileResponse(os.path.join(frontend_path, "index.html"))
