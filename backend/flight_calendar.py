from datetime import date, timedelta
from math import isfinite
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from serpapi import search_serpapi


class Availability(BaseModel):
    available_from: date
    available_until: date
    trip_days: int = Field(ge=2, le=14, strict=True)

    @model_validator(mode="after")
    def validate_window(self):
        days = (self.available_until - self.available_from).days + 1
        if not 2 <= days <= 14:
            raise ValueError("Choose an availability window of 2 to 14 days.")
        if self.trip_days > days:
            raise ValueError("The entire trip must fit within the availability window.")
        return self

    def pairs(self):
        duration = timedelta(days=self.trip_days - 1)
        last_departure = self.available_until - duration
        for offset in range((last_departure - self.available_from).days + 1):
            departure = self.available_from + timedelta(days=offset)
            yield departure, departure + duration


class CalendarRequest(Availability):
    search_mode: Literal["demo", "live"] = "demo"
    origin: Literal["MEL", "SYD", "BNE"]
    destination: Literal["MEL", "SYD", "BNE"]

    @model_validator(mode="after")
    def validate_route(self):
        if self.origin == self.destination:
            raise ValueError("Origin and destination must be different.")
        if self.search_mode == "live" and self.available_from < date.today():
            raise ValueError("Live availability cannot start in the past.")
        if self.search_mode == "demo" and (self.origin, self.destination) != ("MEL", "SYD"):
            raise ValueError("Demo Mode supports MEL to SYD only.")
        return self


class CalendarFare(BaseModel):
    departure_date: date
    return_date: date
    price: float | None


class CalendarResponse(BaseModel):
    currency: Literal["AUD"] = "AUD"
    candidates: list[CalendarFare]


def normalize_prices(rows: list[dict], pairs: list[tuple[date, date]]) -> list[CalendarFare]:
    eligible = {(start.isoformat(), end.isoformat()) for start, end in pairs}
    prices = {}
    for row in rows:
        outbound, inbound = row.get("outbound_date"), row.get("return_date")
        if not isinstance(outbound, str) or not isinstance(inbound, str):
            continue
        key = (outbound, inbound)
        price = row.get("price")
        if key not in eligible or type(price) not in (int, float) or price <= 0:
            continue
        try:
            price = float(price)
        except OverflowError:
            continue
        if isfinite(price):
            prices[key] = min(price, prices.get(key, price))
    return [
        CalendarFare(
            departure_date=start,
            return_date=end,
            price=prices.get((start.isoformat(), end.isoformat())),
        )
        for start, end in pairs
    ]


def search_calendar(request: CalendarRequest) -> CalendarResponse:
    pairs = list(request.pairs())
    if request.search_mode == "demo":
        estimates = (172, 145, 128, 165, None, 128, 189)
        rows = [
            {
                "outbound_date": start.isoformat(),
                "return_date": end.isoformat(),
                "price": estimates[start.toordinal() % len(estimates)],
            }
            for start, end in pairs
        ]
    else:
        data = search_serpapi({
            "engine": "google_flights_calendar",
            "departure_id": request.origin,
            "arrival_id": request.destination,
            "type": "1",
            "currency": "AUD",
            "gl": "au",
            "hl": "en",
            "date_range_start": pairs[0][0].isoformat(),
            "date_range_end": pairs[-1][0].isoformat(),
            "round_trip_days": request.trip_days - 1,
        }, ("prices",))
        rows = data["prices"]
    return CalendarResponse(candidates=normalize_prices(rows, pairs))
