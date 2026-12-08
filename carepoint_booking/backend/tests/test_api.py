from datetime import datetime, timedelta, timezone


def available_ids(client):
    return {s["id"] for s in client.get("/api/slots").json()}


# ---------- health & auth ----------

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok"}


def test_register_and_duplicate_is_case_insensitive(client):
    data = {"name": "Example User", "email": "example@example.com", "password": "Password12345"}
    r = client.post("/api/auth/register", json=data)
    assert r.status_code == 201
    assert r.json()["role"] == "customer"
    assert "password_hash" not in r.json()
    assert client.post("/api/auth/register", json={**data, "email": "EXAMPLE@example.com"}).status_code == 409


def test_register_rejects_weak_password(client):
    r = client.post("/api/auth/register", json={"name": "Weak", "email": "weak@example.com", "password": "onlyletters"})
    assert r.status_code == 422


def test_login_wrong_password_and_unknown_email(client):
    assert client.post("/api/auth/login", json={"email": "admin@example.com", "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"}).status_code == 401


def test_oauth2_form_login_for_docs(client):
    r = client.post("/api/auth/token", data={"username": "admin@example.com", "password": "TestAdmin123!"})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "admin"


def test_me_requires_valid_token(client, new_customer):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert client.get("/api/auth/me", headers=new_customer()).status_code == 200


def test_customer_cannot_use_admin_endpoints(client, new_customer):
    headers = new_customer()
    assert client.get("/api/admin/bookings", headers=headers).status_code == 403
    assert client.get("/api/admin/slots", headers=headers).status_code == 403


# ---------- slots (admin) ----------

def test_slot_validation(client, admin_headers):
    now = datetime.now(timezone.utc)
    past = {"service_name": "X ray", "starts_at": (now - timedelta(hours=2)).isoformat(), "ends_at": (now - timedelta(hours=1)).isoformat()}
    backwards = {"service_name": "X ray", "starts_at": (now + timedelta(hours=2)).isoformat(), "ends_at": (now + timedelta(hours=1)).isoformat()}
    naive = {"service_name": "X ray", "starts_at": "2099-01-01T09:00:00", "ends_at": "2099-01-01T10:00:00"}
    for body in (past, backwards, naive):
        assert client.post("/api/admin/slots", json=body, headers=admin_headers).status_code == 422


def test_services_list_is_cleaned(client):
    r = client.get("/api/services")
    assert r.status_code == 200
    assert r.json() == ["General consultation", "Dental check-up", "Physiotherapy", "Blood test", "Eye exam", "X ray"]


def test_slot_service_must_be_configured(client, admin_headers):
    start = datetime.now(timezone.utc) + timedelta(days=300)
    body = {"starts_at": start.isoformat(), "ends_at": (start + timedelta(minutes=30)).isoformat()}
    r = client.post("/api/admin/slots", json={**body, "service_name": "Brain surgery"}, headers=admin_headers)
    assert r.status_code == 422
    r = client.post("/api/admin/slots", json={**body, "service_name": "  dental   CHECK-UP "}, headers=admin_headers)
    assert r.status_code == 201
    assert r.json()["service_name"] == "Dental check-up"


def test_deactivate_and_activate_slot(client, admin_headers, new_slot):
    slot = new_slot()
    r = client.delete(f"/api/admin/slots/{slot['id']}", headers=admin_headers)
    assert r.status_code == 200 and r.json()["active"] is False
    assert slot["id"] not in available_ids(client)
    r = client.patch(f"/api/admin/slots/{slot['id']}/activate", headers=admin_headers)
    assert r.status_code == 200 and r.json()["active"] is True
    assert slot["id"] in available_ids(client)


def test_cannot_deactivate_booked_slot(client, admin_headers, new_customer, new_slot):
    slot = new_slot()
    client.post("/api/bookings", json={"slot_id": slot["id"]}, headers=new_customer())
    assert client.delete(f"/api/admin/slots/{slot['id']}", headers=admin_headers).status_code == 409
    admin_view = {s["id"]: s for s in client.get("/api/admin/slots", headers=admin_headers).json()}
    assert admin_view[slot["id"]]["booked"] is True


def test_service_filter(client, new_slot):
    dental = new_slot("Dental check-up")
    other = new_slot("Physiotherapy")
    ids = {s["id"] for s in client.get("/api/slots", params={"service": "dental"}).json()}
    assert dental["id"] in ids and other["id"] not in ids


# ---------- bookings ----------

def test_book_unknown_slot(client, new_customer):
    assert client.post("/api/bookings", json={"slot_id": 9876}, headers=new_customer()).status_code == 404


def test_book_cancel_and_rebook(client, new_customer, new_slot):
    """Regression: a cancelled slot must be bookable again."""
    slot = new_slot()
    alice, bob = new_customer(), new_customer()

    r = client.post("/api/bookings", json={"slot_id": slot["id"], "notes": "  first visit  "}, headers=alice)
    assert r.status_code == 201
    booking = r.json()
    assert booking["notes"] == "first visit"
    assert slot["id"] not in available_ids(client)

    assert client.post("/api/bookings", json={"slot_id": slot["id"]}, headers=bob).status_code == 409

    r = client.patch(f"/api/bookings/{booking['id']}/cancel", headers=alice)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled" and r.json()["cancelled_at"]
    assert slot["id"] in available_ids(client)

    assert client.post("/api/bookings", json={"slot_id": slot["id"]}, headers=bob).status_code == 201
    assert client.patch(f"/api/bookings/{booking['id']}/cancel", headers=alice).status_code == 400


def test_reschedule(client, new_customer, new_slot):
    first, second = new_slot(), new_slot()
    headers = new_customer()
    booking = client.post("/api/bookings", json={"slot_id": first["id"]}, headers=headers).json()

    r = client.patch(f"/api/bookings/{booking['id']}/reschedule", json={"slot_id": second["id"]}, headers=headers)
    assert r.status_code == 200
    assert r.json()["slot"]["id"] == second["id"]
    assert first["id"] in available_ids(client)
    assert second["id"] not in available_ids(client)

    same = client.patch(f"/api/bookings/{booking['id']}/reschedule", json={"slot_id": second["id"]}, headers=headers)
    assert same.status_code == 400


def test_cannot_double_book_same_time(client, admin_headers, new_customer):
    start = datetime.now(timezone.utc) + timedelta(days=200)
    def slot(service):
        body = {"service_name": service, "starts_at": start.isoformat(), "ends_at": (start + timedelta(hours=1)).isoformat()}
        return client.post("/api/admin/slots", json=body, headers=admin_headers).json()
    a, b = slot("Blood test"), slot("Eye exam")
    headers = new_customer()
    assert client.post("/api/bookings", json={"slot_id": a["id"]}, headers=headers).status_code == 201
    assert client.post("/api/bookings", json={"slot_id": b["id"]}, headers=headers).status_code == 409


def test_bookings_are_private(client, new_customer, new_slot):
    owner, stranger = new_customer(), new_customer()
    booking = client.post("/api/bookings", json={"slot_id": new_slot()["id"]}, headers=owner).json()
    assert client.patch(f"/api/bookings/{booking['id']}/cancel", headers=stranger).status_code == 404
    assert booking["id"] not in {b["id"] for b in client.get("/api/bookings/mine", headers=stranger).json()}
    assert booking["id"] in {b["id"] for b in client.get("/api/bookings/mine", headers=owner).json()}


def test_admin_sees_and_cancels_any_booking(client, admin_headers, new_customer, new_slot):
    booking = client.post("/api/bookings", json={"slot_id": new_slot()["id"]}, headers=new_customer()).json()
    all_bookings = client.get("/api/admin/bookings", params={"status": "confirmed"}, headers=admin_headers).json()
    assert booking["id"] in {b["id"] for b in all_bookings}
    assert client.patch(f"/api/bookings/{booking['id']}/cancel", headers=admin_headers).status_code == 200
    cancelled = client.get("/api/admin/bookings", params={"status": "cancelled"}, headers=admin_headers).json()
    assert booking["id"] in {b["id"] for b in cancelled}
