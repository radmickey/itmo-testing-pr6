from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from booking.service import BookingService, BookingError


def at(hour, minute=0):
    return datetime(2026, 12, 8, hour, minute)


class TestSystem(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Path(directory.name) / "booking.sqlite3"
        self.now = at(9)
        self.notifications = []
        self.service = self.open()

    def open(self):
        return BookingService(self.db, self.notifications.append, lambda: self.now)

    def create(self, room="r1", user="u1", start=at(10), end=at(11)):
        booking = self.service.create(room, user, start, end)
        self.assertIsNotNone(booking)
        return booking

    def assert_error(self, code, call):
        with self.assertRaises(BookingError) as caught:
            call()
        self.assertEqual(caught.exception.code, code)

    def test_create_and_persist(self):
        booking = self.create()
        self.assertEqual(booking.status, "ACTIVE")
        self.assertEqual(self.open().get(booking.id), booking)
        self.assertEqual(self.open().list_room("r1"), [booking])
        self.assertEqual(len(self.notifications), 1)

    def test_conflict_touching_and_other_room(self):
        first = self.create()
        self.assert_error("BOOKING_CONFLICT", lambda: self.create(start=at(10, 30)))
        touching = self.create(start=at(11), end=at(12))
        other = self.create(room="r2")
        self.assertEqual(self.service.list_room("r1"), [first, touching])
        self.assertEqual(self.service.list_room("r2"), [other])
        self.assertEqual(len(self.notifications), 3)

    def test_cancel_and_rebook(self):
        old = self.create()
        cancelled = self.service.cancel(old.id, "u1")
        self.assertEqual(cancelled.status, "CANCELLED")
        new = self.create(user="u2")
        self.assertNotEqual(old.id, new.id)
        self.assertEqual(self.open().get(old.id).status, "CANCELLED")
        self.assertEqual(self.open().get(new.id).status, "ACTIVE")
        self.assertEqual(len(self.notifications), 2)

    def test_reject_cancellation(self):
        booking = self.create()
        self.assert_error("NOT_OWNER", lambda: self.service.cancel(booking.id, "u2"))
        self.now = at(10)
        self.assert_error("ALREADY_STARTED", lambda: self.service.cancel(booking.id, "u1"))
        self.assertEqual(self.service.get(booking.id).status, "ACTIVE")
