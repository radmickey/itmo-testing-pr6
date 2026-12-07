from datetime import datetime
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from booking.api import create_app
from booking.service import Booking, BookingError, BookingService


START = datetime(2026, 12, 8, 10)
END = datetime(2026, 12, 8, 11)
BOOKING = Booking("b1", "r1", "u1", START, END, "ACTIVE")
BODY = {"room_id": "r1", "user_id": "u1", "start": "2026-12-08T10:00:00",
        "end": "2026-12-08T11:00:00"}
EXPECTED = {"id": "b1", **BODY, "status": "ACTIVE"}


@pytest.fixture
def api():
    service = Mock(spec=BookingService)
    service.create.return_value = BOOKING
    service.get.return_value = BOOKING
    service.list_room.return_value = [BOOKING]
    service.cancel.return_value = Booking("b1", "r1", "u1", START, END, "CANCELLED")
    return TestClient(create_app(service)), service


def test_create_returns_booked_resource(api):
    client, service = api
    response = client.post("/bookings", json=BODY)
    assert response.status_code == 201
    assert response.json() == EXPECTED
    service.create.assert_called_once_with("r1", "u1", START, END)


def test_get_existing_booking(api):
    client, service = api
    response = client.get("/bookings/b1")
    assert response.status_code == 200
    assert response.json() == EXPECTED
    service.get.assert_called_once_with("b1")


def test_list_room_bookings(api):
    client, service = api
    response = client.get("/rooms/r1/bookings")
    assert response.status_code == 200
    assert response.json() == [EXPECTED]
    service.list_room.assert_called_once_with("r1")


def test_cancel_updates_returned_status(api):
    client, service = api
    response = client.post("/bookings/b1/cancel", json={"user_id": "u1"})
    assert response.status_code == 200
    assert response.json() == {**EXPECTED, "status": "CANCELLED"}
    service.cancel.assert_called_once_with("b1", "u1")


@pytest.mark.parametrize("code,status", [("ROOM_NOT_FOUND", 404), ("BOOKING_CONFLICT", 409),
    ("INVALID_TIME_INTERVAL", 422), ("OUTSIDE_WORKING_HOURS", 422), ("INVALID_BOOKING_DURATION", 422)])
def test_create_business_errors(api, code, status):
    client, service = api
    service.create.side_effect = BookingError(code)
    response = client.post("/bookings", json=BODY)
    assert response.status_code == status
    assert response.json() == {"detail": code}


@pytest.mark.parametrize("code,status", [("NOT_OWNER", 403), ("NOT_ACTIVE", 409),
    ("ALREADY_STARTED", 409), ("BOOKING_NOT_FOUND", 404)])
def test_cancel_business_errors(api, code, status):
    client, service = api
    service.cancel.side_effect = BookingError(code)
    response = client.post("/bookings/b1/cancel", json={"user_id": "u1"})
    assert response.status_code == status
    assert response.json() == {"detail": code}


def test_invalid_datetime_is_rejected(api):
    client, service = api
    response = client.post("/bookings", json={**BODY, "start": "not-a-date"})
    assert response.status_code == 422
    service.create.assert_not_called()


def test_aware_datetime_is_rejected(api):
    client, service = api
    response = client.post("/bookings", json={**BODY, "start": "2026-12-08T10:00:00+03:00"})
    assert response.status_code == 422
    service.create.assert_not_called()


def test_missing_booking(api):
    client, service = api
    service.get.side_effect = BookingError("BOOKING_NOT_FOUND")
    response = client.get("/bookings/unknown")
    assert response.status_code == 404
    assert response.json() == {"detail": "BOOKING_NOT_FOUND"}
