import { useState } from "react";
import { Plane } from "lucide-react";
import FlightRoute from "./FlightRoute";

const LOGO_URL = /^https:\/\/www\.gstatic\.com\/flights\/airline_logos\/\d+px\/[A-Za-z0-9_-]+\.png$/;

function AirlineLogo({ url }) {
  const [failed, setFailed] = useState(false);
  if (failed || typeof url !== "string" || !LOGO_URL.test(url)) {
    return <Plane size={20} aria-hidden="true" />;
  }
  return (
    <img
      src={url}
      alt=""
      width="20"
      height="20"
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
    />
  );
}

function Carrier({ segment }) {
  return (
    <span className="flight-carrier">
      <AirlineLogo key={segment.airline_logo} url={segment.airline_logo} />
      {segment.airline}
    </span>
  );
}

export default function FlightMetadata({ flight, direction }) {
  const segments = Array.isArray(flight.segments) ? flight.segments : [];
  const label = direction === "outbound" ? "Outbound" : "Return";

  const carriers = new Map();
  const numbers = [];
  for (const segment of segments) {
    if (segment.airline && !carriers.has(segment.airline)) {
      carriers.set(segment.airline, segment);
    }
    if (segment.flight_number) numbers.push(segment.flight_number);
  }

  return (
    <div className="trip-flight-row flight-metadata">
      <div className="flight-header">
        {segments.length > 0 && (
          <div className="flight-identifiers">
            {carriers.size ? (
              [...carriers.values()].map((segment) => (
                <Carrier key={segment.airline} segment={segment} />
              ))
            ) : (
              <Carrier segment={segments[0]} />
            )}
            {numbers.length > 0 && <span>{numbers.join(" · ")}</span>}
          </div>
        )}
        <span className="flight-direction">{label}</span>
      </div>
      <FlightRoute flight={flight} />
      {segments.length > 1 && (
        <details>
          <summary>{label} segments ({segments.length})</summary>
          <ol>
            {segments.map((segment, index) => (
              <li key={index}>
                <div className="flight-identifiers">
                  <Carrier segment={segment} />
                  {segment.flight_number}
                </div>
                <FlightRoute flight={segment} showDates />
              </li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}
