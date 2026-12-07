from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
import sqlite3
from uuid import uuid4

from booking.rules import validate_interval, can_cancel


@dataclass(frozen=True)
class Booking:
    id: str
    room_id: str
    user_id: str
    start: datetime
    end: datetime
    status: str

    @classmethod
    def from_row(cls, row):
        return cls(row[0], row[1], row[2], datetime.fromisoformat(row[3]),
                   datetime.fromisoformat(row[4]), row[5])


class BookingError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


class BookingService:
    def __init__(self, db, notify, clock):
        self.db = db
        self.notify = notify
        self.clock = clock
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("CREATE TABLE IF NOT EXISTS rooms (id TEXT PRIMARY KEY)")
            connection.executemany("INSERT OR IGNORE INTO rooms VALUES (?)", [("r1",), ("r2",)])
            connection.execute("""CREATE TABLE IF NOT EXISTS bookings (
                id TEXT PRIMARY KEY, room_id TEXT NOT NULL, user_id TEXT NOT NULL,
                start TEXT NOT NULL, end TEXT NOT NULL, status TEXT NOT NULL,
                FOREIGN KEY(room_id) REFERENCES rooms(id))""")

    def create(self, room, user, start, end):
        error = validate_interval(start, end)
        if error:
            raise BookingError(error)
        booking = Booking(str(uuid4()), room, user, start, end, "ACTIVE")
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            if not connection.execute("SELECT 1 FROM rooms WHERE id = ?", (room,)).fetchone():
                raise BookingError("ROOM_NOT_FOUND")
            conflict = connection.execute("""SELECT 1 FROM bookings WHERE room_id = ?
                AND status = 'ACTIVE' AND start < ? AND end > ?""",
                (room, end.isoformat(), start.isoformat())).fetchone()
            if conflict:
                raise BookingError("BOOKING_CONFLICT")
            connection.execute("INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?)",
                (booking.id, room, user, start.isoformat(), end.isoformat(), booking.status))
        self.notify(booking)
        return booking

    def get(self, booking_id):
        with closing(sqlite3.connect(self.db)) as connection:
            row = connection.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        if row is None:
            raise BookingError("BOOKING_NOT_FOUND")
        return Booking.from_row(row)

    def list_room(self, room):
        with closing(sqlite3.connect(self.db)) as connection:
            rows = connection.execute("SELECT * FROM bookings WHERE room_id = ? ORDER BY start, rowid", (room,)).fetchall()
        return [Booking.from_row(row) for row in rows]

    def cancel(self, booking_id, actor):
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
            if row is None:
                raise BookingError("BOOKING_NOT_FOUND")
            booking = Booking.from_row(row)
            error = can_cancel(booking.user_id, actor, booking.status, booking.start, self.clock())
            if error:
                raise BookingError(error)
            connection.execute("UPDATE bookings SET status = 'CANCELLED' WHERE id = ?", (booking_id,))
        return self.get(booking_id)
