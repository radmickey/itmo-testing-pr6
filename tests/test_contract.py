from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import datetime
from unittest import TestCase
from unittest.mock import create_autospec

from booking.notification import NotificationAdapter, NotificationService
from booking.service import BookingService, BookingError


class TestNotificationContract(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.external = create_autospec(NotificationService, instance=True, spec_set=True)
        self.start = datetime(2026, 12, 8, 10, 15, 30)
        self.end = datetime(2026, 12, 8, 11, 45, 45)
        self.service = BookingService(Path(directory.name) / "db.sqlite3",
                                      NotificationAdapter(self.external),
                                      lambda: datetime(2026, 12, 8, 9))

    def create(self):
        return self.service.create("r1", "u1", self.start, self.end)

    def test_exact_notification_identifiers(self):
        booking = self.create()
        self.external.send_booking_created.assert_called_once_with(
            user_id="u1", booking_id=booking.id, room_id="r1",
            start=self.start, end=self.end)

    def test_datetime_precision_and_types(self):
        self.create()
        self.assertEqual(self.external.send_booking_created.call_count, 1)
        payload = self.external.send_booking_created.call_args.kwargs
        self.assertIsInstance(payload["start"], datetime)
        self.assertIsInstance(payload["end"], datetime)
        self.assertEqual(payload["start"].isoformat(), "2026-12-08T10:15:30")
        self.assertEqual(payload["end"].isoformat(), "2026-12-08T11:45:45")

    def test_conflict_does_not_notify(self):
        self.create()
        with self.assertRaises(BookingError):
            self.create()
        self.assertEqual(self.external.send_booking_created.call_count, 1)

    def test_cancel_does_not_notify(self):
        booking = self.create()
        self.service.cancel(booking.id, "u1")
        self.assertEqual(self.external.send_booking_created.call_count, 1)
