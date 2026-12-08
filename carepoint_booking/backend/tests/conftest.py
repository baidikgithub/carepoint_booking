import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

# Test configuration must be set before the app is imported. Real environment
# variables take precedence over the project .env file, so tests never touch it.
TEST_DB = Path(__file__).parent / "test_booking.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-only-secret-" + "x" * 40
os.environ["ADMIN_NAME"] = "Test Admin"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "TestAdmin123!"
os.environ["SERVICES"] = "General consultation, Dental check-up,Physiotherapy,Blood test,Eye exam,X ray,dental CHECK-UP,"

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.db import Base, engine
    from app.main import app

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as test_client:  # runs lifespan -> seeds the admin account
        yield test_client
    engine.dispose()
    TEST_DB.unlink(missing_ok=True)


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def admin_headers(client):
    r = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "TestAdmin123!"})
    assert r.status_code == 200, r.text
    return _auth(r.json()["access_token"])


@pytest.fixture
def new_customer(client):
    """Factory: registers a fresh customer and returns their auth headers."""
    def make() -> dict:
        email = f"user-{uuid.uuid4().hex[:8]}@example.com"
        r = client.post("/api/auth/register", json={"name": "Test User", "email": email, "password": "Password12345"})
        assert r.status_code == 201, r.text
        r = client.post("/api/auth/login", json={"email": email, "password": "Password12345"})
        return _auth(r.json()["access_token"])
    return make


_slot_offset = iter(range(1, 10_000))


@pytest.fixture
def new_slot(client, admin_headers):
    """Factory: creates a future slot (each one at a distinct time) and returns its JSON."""
    def make(service: str = "General consultation") -> dict:
        start = datetime.now(timezone.utc) + timedelta(days=1, hours=next(_slot_offset))
        r = client.post(
            "/api/admin/slots",
            headers=admin_headers,
            json={"service_name": service, "starts_at": start.isoformat(), "ends_at": (start + timedelta(minutes=30)).isoformat()},
        )
        assert r.status_code == 201, r.text
        return r.json()
    return make
