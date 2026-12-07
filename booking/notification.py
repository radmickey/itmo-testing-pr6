from datetime import datetime
from typing import Protocol

from booking.service import Booking


class NotificationService(Protocol):
    def send_booking_created(self, *, user_id: str, booking_id: str,
                             room_id: str, start: datetime, end: datetime) -> None: ...


class NotificationAdapter:
    def __init__(self, external: NotificationService):
        self.external = external

    def __call__(self, booking: Booking) -> None:
        self.external.send_booking_created(user_id=booking.user_id,
                                           booking_id=booking.id,
                                           room_id=booking.room_id,
                                           start=booking.start, end=booking.end)
