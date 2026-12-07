from datetime import datetime, time, timedelta
from typing import Optional


def validate_interval(start: datetime, end: datetime) -> Optional[str]:
    if start >= end:
        return "INVALID_TIME_INTERVAL"
    if start.date() != end.date() or start.time() < time(8) or end.time() > time(20):
        return "OUTSIDE_WORKING_HOURS"
    if not timedelta(minutes=30) <= end - start <= timedelta(hours=2):
        return "INVALID_BOOKING_DURATION"
    return None


def overlaps(start: datetime, end: datetime, other_start: datetime, other_end: datetime) -> bool:
    return start < other_end and other_start < end


def can_cancel(owner: str, actor: str, status: str, start: datetime, now: datetime) -> Optional[str]:
    if owner != actor:
        return "NOT_OWNER"
    if status != "ACTIVE":
        return "NOT_ACTIVE"
    if now >= start:
        return "ALREADY_STARTED"
    return None
