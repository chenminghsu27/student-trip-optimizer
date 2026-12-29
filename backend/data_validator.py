
from datetime import datetime, date
from pydantic import BaseModel, Field, model_validator, ConfigDict, field_serializer


class FlightSegmentData(BaseModel):
    airline: str | None = None
    flight_number: str | None = None
    airline_logo: str | None = None
    departure_airport: str | None = None
    departure: datetime | None = None
    arrival_airport: str | None = None
    arrival: datetime | None = None
    duration: int | None = Field(default=None, gt=0, strict=True)

    @field_serializer("departure", "arrival", when_used="json-unless-none")
    def serialize_time(self, value: datetime) -> str:
        return value.strftime("%Y-%m-%d %H:%M")


class FlightData(BaseModel):
    segments: list[FlightSegmentData] | None = None
    price: float = Field(ge=0, allow_inf_nan=False)
    departure: datetime
    arrival: datetime

    # Optional flight metadata
    departure_airport: str | None = Field(
        default=None,
        min_length=1,
    )
    arrival_airport: str | None = Field(
        default=None,
        min_length=1,
    )
    duration: int | None = Field(
        default=None,
        gt=0,
        strict=True,
    )
    stops: int | None = Field(
        default=None,
        ge=0,
        strict=True,
    )

    @model_validator(mode="after")
    def validate_flight_times(self):
        if self.arrival <= self.departure:
            raise ValueError(
                "Flight arrival must be after departure."
            )
        return self


class TripData(BaseModel):
    name: str = Field(min_length=1)
    outbound: FlightData
    return_flight: FlightData


class HotelData(BaseModel):
    """Validate demo hotels and live hotel quotations."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    price_per_night: float = Field(ge=0, allow_inf_nan=False)
    check_in: str
    check_out: str

    # Optional fields for Google Hotels
    total_price: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )
    check_in_date: date | None = None
    check_out_date: date | None = None
    adults: int | None = Field(default=None, ge=1)
    currency: str | None = None
    rating: float | None = Field(
        default=None,
        ge=0,
        le=5,
    )
    reviews: int | None = Field(default=None, ge=0)
    property_token: str | None = None
    link: str | None = None

    @model_validator(mode="after")
    def validate_live_quote(self):
        if self.total_price is not None:
            if (
                self.check_in_date is None
                or self.check_out_date is None
                or self.adults is None
                or self.currency != "AUD"
            ):
                raise ValueError(
                    "Live hotel quotes require dates, "
                    "adults, and AUD currency."
                )

            if self.check_out_date <= self.check_in_date:
                raise ValueError(
                    "Hotel check-out must be after check-in."
                )

        return self



def serialize_flight(flight: FlightData) -> dict:
    """Serialize validated flight data while preserving metadata."""

    flight_data = flight.model_dump(
        mode="json",
        exclude_none=True,
    )

    flight_data["departure"] = flight.departure.strftime(
        "%Y-%m-%d %H:%M"
    )

    flight_data["arrival"] = flight.arrival.strftime(
        "%Y-%m-%d %H:%M"
    )

    return flight_data


def validate_trips(raw_trips):
    validated = []

    for raw in raw_trips:
        trip = TripData(
            name=raw["name"],
            outbound=raw["outbound"],
            return_flight=raw["return"],
        )

        validated.append({
            "name": trip.name,
            "outbound": serialize_flight(trip.outbound),
            "return": serialize_flight(trip.return_flight),
        })

    return validated



def validate_hotels(raw_hotels):
    """Validate hotels while preserving live quotation fields."""

    validated = []

    for raw in raw_hotels:
        hotel = HotelData.model_validate(raw)

        datetime.strptime(hotel.check_in, "%H:%M")
        datetime.strptime(hotel.check_out, "%H:%M")

        # Exclude optional fields that were not supplied.
        hotel_data = hotel.model_dump(
            mode="json",
            exclude_none=True,
        )

        validated.append(hotel_data)

    return validated
