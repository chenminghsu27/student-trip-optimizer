function formatDate(value) {
  const date = new Date(`${value?.slice(0, 10)}T00:00:00Z`);
  return Number.isFinite(date.getTime())
    ? date.toLocaleDateString("en-AU", { day: "numeric", month: "short", timeZone: "UTC" })
    : "N/A";
}

function FlightEndpoint({ value, airport, showDates, offset = 0 }) {
  const time = value?.split(/[ T]/)[1]?.slice(0, 5) || "N/A";

  return (
    <div className="flight-route-endpoint">
      <strong>{time}{offset !== 0 && <sup>{offset > 0 ? `+${offset}` : offset}</sup>}</strong>
      {airport && <span>{airport}</span>}
      {showDates && <small>{formatDate(value)}</small>}
    </div>
  );
}

export default function FlightRoute({ flight, showDates = false }) {
  const { departure, arrival, duration, stops } = flight;
  const durationText = Number.isInteger(duration) && duration > 0
    ? [Math.floor(duration / 60) && `${Math.floor(duration / 60)}h`, duration % 60 && `${duration % 60}m`].filter(Boolean).join(" ")
    : null;
  const stopsText = Number.isInteger(stops) && stops >= 0
    ? stops === 0 ? "Direct" : `${stops} ${stops === 1 ? "stop" : "stops"}`
    : null;
  const dayOffset = (Date.parse(arrival?.slice(0, 10)) - Date.parse(departure?.slice(0, 10))) / 86400000;

  return (
    <div className="flight-route">
      <FlightEndpoint value={departure} airport={flight.departure_airport} showDates={showDates} />
      <div className="flight-route-connection">
        <span>{durationText}</span>
        <span className="flight-route-arrow" aria-hidden="true" />
        <span>{stopsText}</span>
      </div>
      <FlightEndpoint value={arrival} airport={flight.arrival_airport} showDates={showDates}
        offset={!showDates && Number.isInteger(dayOffset) ? dayOffset : 0} />
    </div>
  );
}
