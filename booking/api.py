from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, NaiveDatetime

from booking.service import Booking, BookingError, BookingService


class CreateBooking(BaseModel):
    room_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    start: NaiveDatetime
    end: NaiveDatetime


class CancelBooking(BaseModel):
    user_id: str = Field(min_length=1)


class BookingResponse(BaseModel):
    id: str
    room_id: str
    user_id: str
    start: NaiveDatetime
    end: NaiveDatetime
    status: str


ERROR_STATUS = {
    "ROOM_NOT_FOUND": 404, "BOOKING_NOT_FOUND": 404,
    "BOOKING_CONFLICT": 409, "NOT_ACTIVE": 409, "ALREADY_STARTED": 409,
    "NOT_OWNER": 403, "INVALID_TIME_INTERVAL": 422,
    "OUTSIDE_WORKING_HOURS": 422, "INVALID_BOOKING_DURATION": 422,
}


def create_app(service: BookingService) -> FastAPI:
    app = FastAPI(title="Meeting Room Booking Service")

    @app.exception_handler(BookingError)
    async def booking_error_handler(request: Request, error: BookingError):
        return JSONResponse(status_code=ERROR_STATUS.get(error.code, 500),
                            content={"detail": error.code})

    @app.post("/bookings", status_code=201, response_model=BookingResponse)
    def create_booking(body: CreateBooking) -> Booking:
        return service.create(body.room_id, body.user_id, body.start, body.end)

    @app.get("/bookings/{booking_id}", response_model=BookingResponse)
    def get_booking(booking_id: str) -> Booking:
        return service.get(booking_id)

    @app.get("/rooms/{room_id}/bookings", response_model=list[BookingResponse])
    def list_bookings(room_id: str) -> list[Booking]:
        return service.list_room(room_id)

    @app.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
    def cancel_booking(booking_id: str, body: CancelBooking) -> Booking:
        return service.cancel(booking_id, body.user_id)

    return app
