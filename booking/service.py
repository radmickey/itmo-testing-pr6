class BookingError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


class BookingService:
    def __init__(self, db, notify, clock):
        pass

    def create(self, room, user, start, end):
        return None

    def get(self, booking_id):
        raise BookingError("NOT_IMPLEMENTED")

    def list_room(self, room):
        return []

    def cancel(self, booking_id, actor):
        raise BookingError("NOT_IMPLEMENTED")
