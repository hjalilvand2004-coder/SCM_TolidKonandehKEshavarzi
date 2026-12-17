"""نقطه ورود FastAPI — سرویس API + سرو کردن فرانتِ بیلد‌شده."""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import FileResponse

from .config import APP_NAME, APP_VERSION, CORS_ORIGINS, FRONTEND_DIST
from .database import Base, engine
from .routers import admin, auth, buyer, producer, supervisor, worker, accountant
from .seed import seed_if_empty
from sqlalchemy.orm import Session
from .database import SessionLocal

app = FastAPI(title=APP_NAME, version=APP_VERSION,
              description="سامانه مدیریت زنجیره تأمین کشاورزی — FastAPI + SQLAlchemy + JWT + RBAC شش‌نقشی")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth, admin, producer, supervisor, worker, accountant, buyer):
    app.include_router(r.router)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seeded = seed_if_empty(db)
        print(f"✅ بانک اطلاعاتی آماده شد — seed نمایشی: {'انجام شد' if seeded else 'موجود بود'}")
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION}


# ── سرو کردن فرانت React بیلد‌شده (اگر frontend/dist موجود باشد) ──
_dist = os.path.join(os.path.dirname(__file__), "..", "..", FRONTEND_DIST)
_dist = os.path.normpath(_dist)
if os.path.isdir(_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(_dist, "assets")), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        full = os.path.join(_dist, path)
        if path and os.path.isfile(full):
            return FileResponse(full)
        return FileResponse(os.path.join(_dist, "index.html"))  # SPA fallback
