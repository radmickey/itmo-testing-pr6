from datetime import datetime
import logging
import os
from zoneinfo import ZoneInfo

from booking.api import create_app
from booking.notification import NotificationAdapter
from booking.service import BookingService


class LoggingNotificationService:
    """Local stub: no network requests or real messages."""

    def send_booking_created(self, *, user_id, booking_id, room_id, start, end):
        logging.getLogger(__name__).info("Booking %s created for user %s in %s: %s–%s",
                                        booking_id, user_id, room_id, start, end)


def moscow_now():
    return datetime.now(ZoneInfo("Europe/Moscow")).replace(tzinfo=None)


def create_application(db=None, external=None, clock=None):
    if db is None:
        db = os.getenv("BOOKING_DB", "booking.sqlite3")
    if external is None:
        external = LoggingNotificationService()
    if clock is None:
        clock = moscow_now
    return create_app(BookingService(db, NotificationAdapter(external), clock))
