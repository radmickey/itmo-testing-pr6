from datetime import time, timedelta


def validate_interval(start, end):
    if start >= end:
        return "INVALID_TIME_INTERVAL"
    if start.date() != end.date() or start.time() < time(8) or end.time() > time(20):
        return "OUTSIDE_WORKING_HOURS"
    if not timedelta(minutes=30) <= end - start <= timedelta(hours=2):
        return "INVALID_BOOKING_DURATION"
    return None


def overlaps(start, end, other_start, other_end):
    return start < other_end and other_start < end


def can_cancel(owner, actor, status, start, now):
    if owner != actor:
        return "NOT_OWNER"
    if status != "ACTIVE":
        return "NOT_ACTIVE"
    if now >= start:
        return "ALREADY_STARTED"
    return None
