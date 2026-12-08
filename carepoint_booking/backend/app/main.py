import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from .auth import DbSession, hash_password
from .config import settings
from .db import SessionLocal
from .models import Role, User
from .routers import admin, auth, bookings, services, slots

logger = logging.getLogger("carepoint")


def seed_admin() -> None:
    """Create the admin account from ADMIN_* settings if it does not exist yet."""
    if not (settings.admin_email and settings.admin_password):
        logger.info("ADMIN_EMAIL / ADMIN_PASSWORD not set; skipping admin account creation")
        return
    email = settings.admin_email.lower()
    try:
        with SessionLocal() as db:
            if db.scalar(select(User.id).where(User.email == email)) is None:
                db.add(User(
                    name=settings.admin_name,
                    email=email,
                    password_hash=hash_password(settings.admin_password),
                    role=Role.ADMIN,
                ))
                db.commit()
                logger.info("Created admin account %s", email)
    except SQLAlchemyError as exc:
        logger.warning("Could not create admin account (did you run 'alembic upgrade head'?): %s", exc)


@asynccontextmanager
async def lifespan(_: FastAPI):
    seed_admin()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(services.router)
app.include_router(slots.router)
app.include_router(bookings.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["health"])
def health(db: DbSession):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(status_code=503, content={"status": "error", "database": "unreachable"})
    return {"status": "ok", "database": "ok"}
