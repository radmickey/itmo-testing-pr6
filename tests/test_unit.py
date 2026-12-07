from datetime import datetime
import unittest

from booking.rules import validate_interval, overlaps, can_cancel


def at(hour, minute=0, day=8):
    return datetime(2026, 12, day, hour, minute)


class TestInterval(unittest.TestCase):
    def test_strict_order(self):
        for start, end in [(at(10), at(10)), (at(11), at(10))]:
            with self.subTest(start=start, end=end):
                self.assertEqual(validate_interval(start, end), "INVALID_TIME_INTERVAL")
        self.assertIsNone(validate_interval(at(10), at(11)))

    def test_working_hours(self):
        for start, end, expected in [
            (at(8), at(8, 30), None), (at(19, 30), at(20), None),
            (at(7, 59), at(8, 30), "OUTSIDE_WORKING_HOURS"),
            (at(19, 30), at(20, 1), "OUTSIDE_WORKING_HOURS"),
            (at(19, 30), at(8, 30, 9), "OUTSIDE_WORKING_HOURS"),
        ]:
            with self.subTest(start=start, end=end):
                self.assertEqual(validate_interval(start, end), expected)

    def test_duration_boundaries(self):
        for end, expected in [
            (at(10, 29), "INVALID_BOOKING_DURATION"), (at(10, 30), None),
            (at(12), None), (at(12, 1), "INVALID_BOOKING_DURATION"),
        ]:
            with self.subTest(end=end):
                self.assertEqual(validate_interval(at(10), end), expected)

    def test_overlap(self):
        for start, end, expected in [
            (at(9), at(10), False), (at(11), at(12), False),
            (at(9, 30), at(10, 30), True), (at(10, 30), at(11, 30), True),
            (at(10), at(11), True), (at(9), at(12), True),
            (at(10, 15), at(10, 45), True),
        ]:
            with self.subTest(start=start, end=end):
                self.assertEqual(overlaps(at(10), at(11), start, end), expected)

    def test_cancel_rules(self):
        for owner, actor, status, now, expected in [
            ("u1", "u1", "ACTIVE", at(9, 59), None),
            ("u1", "u2", "ACTIVE", at(9), "NOT_OWNER"),
            ("u1", "u1", "CANCELLED", at(9), "NOT_ACTIVE"),
            ("u1", "u1", "ACTIVE", at(10), "ALREADY_STARTED"),
            ("u1", "u1", "ACTIVE", at(10, 1), "ALREADY_STARTED"),
        ]:
            with self.subTest(actor=actor, status=status, now=now):
                self.assertEqual(can_cancel(owner, actor, status, at(10), now), expected)
