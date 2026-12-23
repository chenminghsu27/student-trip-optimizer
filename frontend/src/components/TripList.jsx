import { useState } from "react";
import {
  PlaneTakeoff,
  PlaneLanding,
  BedDouble,
  ArrowRight,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

import TripDetails from "./TripDetails";
import { formatUsableHours } from "../utils/formatTime";
import "./TripList.css";

function formatPrice(value) {
  return `A$${Number(value).toFixed(2)}`;
}

function formatTime(value) {
  return value?.split(/[ T]/)[1]?.slice(0, 5) ?? "N/A";
}

function formatDuration(minutes) {
  if (!Number.isInteger(minutes) || minutes <= 0) {
    return null;
  }

  const hours = Math.floor(minutes / 60);
  const remaining = minutes % 60;

  return [hours > 0 ? `${hours}h` : "", remaining > 0 ? `${remaining}m` : ""]
    .filter(Boolean)
    .join(" ");
}

function getArrivalDayOffset(departure, arrival) {
  const start = Date.parse(departure?.slice(0, 10));
  const end = Date.parse(arrival?.slice(0, 10));

  if (!Number.isFinite(start) || !Number.isFinite(end)) {
    return 0;
  }

  return Math.round((end - start) / 86400000);
}

function formatStops(stops) {
  if (!Number.isInteger(stops) || stops < 0) {
    return null;
  }

  if (stops === 0) return "Direct";

  return `${stops} ${stops === 1 ? "stop" : "stops"}`;
}

function getHotelNights(trip) {
  const hotel = trip.accommodation;

  if (hotel.check_in_date && hotel.check_out_date) {
    const start = Date.parse(hotel.check_in_date);
    const end = Date.parse(hotel.check_out_date);
    const nights = (end - start) / 86400000;

    if (Number.isInteger(nights) && nights > 0) {
      return nights;
    }
  }

  return null;
}

function FlightRow({ flight, direction }) {
  const Icon = direction === "outbound" ? PlaneTakeoff : PlaneLanding;

  const duration = formatDuration(flight.duration);
  const stops = formatStops(flight.stops);

  const dayOffset = getArrivalDayOffset(flight.departure, flight.arrival);

  return (
    <div className="trip-flight-row">
      <Icon
        size={16}
        className="trip-flight-icon"
        aria-label={direction === "outbound" ? "Outbound" : "Return"}
      />

      <div className="trip-flight-endpoint">
        <span>{formatTime(flight.departure)}</span>

        <span className="trip-airport">{flight.departure_airport}</span>
      </div>

      <ArrowRight size={14} className="trip-flight-arrow" aria-hidden="true" />

      <div className="trip-flight-endpoint">
        <span>
          {formatTime(flight.arrival)}

          {dayOffset !== 0 && (
            <sup>{dayOffset > 0 ? `+${dayOffset}` : dayOffset}</sup>
          )}
        </span>

        <span className="trip-airport">{flight.arrival_airport}</span>
      </div>

      <div className="trip-flight-meta">
        {duration && <span>{duration}</span>}

        {duration && stops && (
          <span className="trip-meta-separator" aria-hidden="true">
            ·
          </span>
        )}

        {stops && <span>{stops}</span>}
      </div>
    </div>
  );
}

function TripList({ trips = [], recommendation = null }) {
  const [expandedTripId, setExpandedTripId] = useState(null);

  const toggleTrip = (id) => {
    setExpandedTripId((current) => (current === id ? null : id));
  };

  if (trips.length === 0) return null;

  return (
    <section className={recommendation ? "recommendation-trip-list" : "trip-list-section"}>
      {!recommendation && <div className="trip-list-heading">
        <h3>Compare Trips</h3>
        <span>{trips.length} options</span>
      </div>}

      <div className="trip-list">
        {trips.map((trip) => {
          const isExpanded = expandedTripId === trip.id;
          const nights = getHotelNights(trip);
          const labels = recommendation
            ? [...new Set([recommendation.label, ...trip.ranking.labels])]
            : trip.ranking.labels;

          return (
            <article className="trip-list-item" key={trip.id}>
              {/* Date and total price */}
              <div className="trip-list-main">
                <h4 className="trip-list-date">{trip.name}</h4>

                <div className="trip-list-price">
                  <strong>{formatPrice(trip.price.total)}</strong>
                </div>
              </div>

              {/* Recommendation labels */}
              {labels.length > 0 && (
                <div className="trip-list-labels">
                  {labels.map((label) => (
                    <span className="trip-list-label" key={label}>
                      {label}
                    </span>
                  ))}
                </div>
              )}

              {/* Main comparison metrics */}
              <div className="trip-list-metrics">
                <div className="trip-metric">
                  <span>Usable Time</span>

                  <strong>{formatUsableHours(trip.travel.usableHours)}</strong>
                </div>

                <div className="trip-metric">
                  <span>Cost per Hour</span>

                  <strong>{formatPrice(trip.price.perHour)}</strong>
                </div>
              </div>

              {/* Flight and accommodation information */}
              <div className="trip-flight-summary">
                {/* Flight information */}
                <div className="trip-flight-group">
                  <FlightRow
                    flight={trip.travel.outbound}
                    direction="outbound"
                  />

                  <FlightRow flight={trip.travel.inbound} direction="inbound" />
                </div>

                {/* Accommodation information */}
                <div className="trip-accommodation-panel">
                  <span className="trip-accommodation-label">
                    Accommodation
                  </span>

                  <div className="trip-accommodation-row">
                    <BedDouble size={16} aria-hidden="true" />

                    <span className="trip-accommodation-name">
                      {trip.accommodation.name}
                    </span>

                    {nights !== null && (
                      <span className="trip-hotel-nights">
                        {nights} {nights === 1 ? "night" : "nights"}
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Expandable details */}
              <div className="trip-list-footer">
                {recommendation?.action}
                <button
                  type="button"
                  className="trip-details-toggle"
                  aria-expanded={isExpanded}
                  onClick={() => toggleTrip(trip.id)}
                >
                  {isExpanded ? "Hide Details" : "View Details"}

                  {isExpanded ? (
                    <ChevronUp size={16} aria-hidden="true" />
                  ) : (
                    <ChevronDown size={16} aria-hidden="true" />
                  )}
                </button>
              </div>

              {recommendation?.explanation}
              {isExpanded && <TripDetails trip={trip} />}
            </article>
          );
        })}
      </div>
    </section>
  );
}

export default TripList;
