from datetime import datetime
from unittest.mock import Mock

from fastapi.testclient import TestClient

from booking.main import create_application


BODY = {"room_id": "r1", "user_id": "u1", "start": "2026-12-08T10:00:00",
        "end": "2026-12-08T11:00:00"}


def test_http_lifecycle_with_persistent_storage(tmp_path):
    db = tmp_path / "booking.sqlite3"
    external = Mock()
    now = lambda: datetime(2026, 12, 8, 9)
    client = TestClient(create_application(db, external, now))
    created = client.post("/bookings", json=BODY)
    assert created.status_code == 201
    booking = created.json()
    bid = booking["id"]
    assert booking["status"] == "ACTIVE"
    assert client.post("/bookings", json=BODY).status_code == 409
    cancelled = client.post(f"/bookings/{bid}/cancel", json={"user_id": "u1"})
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    assert client.post(f"/bookings/{bid}/cancel", json={"user_id": "u1"}).status_code == 409
    second = client.post("/bookings", json={**BODY, "user_id": "u2"})
    assert second.status_code == 201
    assert second.json()["id"] != bid
    restarted = TestClient(create_application(db, external, now))
    assert restarted.get(f"/bookings/{bid}").json()["status"] == "CANCELLED"
    assert {item["status"] for item in restarted.get("/rooms/r1/bookings").json()} == {"ACTIVE", "CANCELLED"}
    assert external.send_booking_created.call_count == 2


def test_http_invalid_booking_has_no_side_effects(tmp_path):
    external = Mock()
    client = TestClient(create_application(tmp_path / "db.sqlite3", external,
                                           lambda: datetime(2026, 12, 8, 9)))
    response = client.post("/bookings", json={**BODY, "end": "2026-12-08T10:29:00"})
    assert response.status_code == 422
    assert response.json() == {"detail": "INVALID_BOOKING_DURATION"}
    assert client.get("/rooms/r1/bookings").json() == []
    external.send_booking_created.assert_not_called()


def test_unknown_room_and_booking(tmp_path):
    external = Mock()
    client = TestClient(create_application(tmp_path / "db.sqlite3", external,
                                           lambda: datetime(2026, 12, 8, 9)))
    assert client.post("/bookings", json={**BODY, "room_id": "unknown"}).json() == {"detail": "ROOM_NOT_FOUND"}
    assert client.get("/bookings/unknown").json() == {"detail": "BOOKING_NOT_FOUND"}
    assert client.post("/bookings/unknown/cancel", json={"user_id": "u1"}).json() == {"detail": "BOOKING_NOT_FOUND"}
    external.send_booking_created.assert_not_called()


def test_default_application_uses_configured_database(tmp_path, monkeypatch):
    db = tmp_path / "configured.sqlite3"
    monkeypatch.setenv("BOOKING_DB", str(db))
    client = TestClient(create_application())
    # A distant future date keeps this test independent of the wall clock.
    response = client.post("/bookings", json={**BODY, "start": "2099-12-08T10:00:00",
                                               "end": "2099-12-08T11:00:00"})
    assert response.status_code == 201
    assert db.is_file()
    assert client.post(f"/bookings/{response.json()['id']}/cancel", json={"user_id": "u1"}).status_code == 200
