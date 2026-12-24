import { useState } from "react";
import {
  PlaneTakeoff,
  PlaneLanding,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

import TripDetails from "./TripDetails";
import FlightRoute from "./FlightRoute";
import AccommodationInfo from "./AccommodationInfo";
import { formatPrice, getTripDeltas } from "../utils/tripPrices";
import { formatUsableHours } from "../utils/formatTime";
import "./TripList.css";

function FlightRow({ flight, direction }) {
  const Icon = direction === "outbound" ? PlaneTakeoff : PlaneLanding;

  return (
    <div className="trip-flight-row">
      <Icon size={16} className="trip-flight-icon"
        aria-label={direction === "outbound" ? "Outbound" : "Return"} />
      <FlightRoute flight={flight} />
    </div>
  );
}

function Delta({ delta }) {
  if (!delta) return null;

  return (
    <span className={`trip-delta ${delta.favorable ? "is-favorable" : "is-unfavorable"}`}>
      {delta.text}
    </span>
  );
}

function TripList({ trips = [], recommendation = null, baseline = null }) {
  const [expandedTripId, setExpandedTripId] = useState(null);

  const toggleTrip = (id) => {
    setExpandedTripId((current) => (current === id ? null : id));
  };

  if (trips.length === 0) return null;

  return (
    <section className={recommendation ? "recommendation-trip-list" : "trip-list-section"}>
      {!recommendation && (
        <div className="trip-list-heading">
          <div>
            <h3>Compare Trips</h3>
            {baseline && (
              <p className="trip-comparison-note">
                All differences are compared with {baseline.title}.
              </p>
            )}
          </div>
          <span>{trips.length} options</span>
        </div>
      )}

      <div className="trip-list">
        {trips.map((trip) => {
          const isExpanded = expandedTripId === trip.id;
          const deltas = recommendation ? null : getTripDeltas(trip, baseline?.trip);
          const showTotalDelta = baseline?.id !== "most_time";
          const showTimeDelta = baseline?.id !== "cheapest";
          const showHourlyDelta = baseline?.id === "best_balance";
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
                  {showTotalDelta && <Delta delta={deltas?.total} />}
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
                  {showTimeDelta && <Delta delta={deltas?.time} />}
                </div>

                <div className="trip-metric">
                  <span>Cost per Hour</span>

                  <strong>{formatPrice(trip.price.perHour)}</strong>
                  {showHourlyDelta && <Delta delta={deltas?.perHour} />}
                </div>
              </div>

              {/* Flight and accommodation information */}
              <div className="trip-flight-summary">
                {/* Flight information */}
                <div className="trip-flight-group">
                  <span className="trip-summary-heading">Flights</span>
                  <FlightRow
                    flight={trip.travel.outbound}
                    direction="outbound"
                  />

                  <FlightRow flight={trip.travel.inbound} direction="inbound" />
                </div>

                {/* Accommodation information */}
                <div className="trip-accommodation-panel">
                  <span className="trip-summary-heading">Accommodation</span>
                  <AccommodationInfo trip={trip} />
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
