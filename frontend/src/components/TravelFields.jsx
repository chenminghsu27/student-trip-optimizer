import { CircleHelp } from "lucide-react";

export default function TravelFields({ preferences, handleChange, children, explore = false }) {
  return (
    <>
      {/* V7.4 — Search Mode */}
      <div className="form-group">
        <label htmlFor="search_mode">Search Mode</label>

        <select
          id="search_mode"
          name="search_mode"
          value={preferences.search_mode}
          onChange={handleChange}
        >
          <option value="demo">Demo — Sample Data</option>
          <option value="live">{explore ? "Live — Estimated Airfares" : "Live — Real Flights & Hotels"}</option>
        </select>
      </div>
      <div className="form-group">
        <label htmlFor="origin">Origin Airport</label>
        <select
          id="origin"
          name="origin"
          value={preferences.origin}
          onChange={handleChange}
          required
        >
          <option value="MEL">Melbourne (MEL)</option>
          <option value="SYD">Sydney (SYD)</option>
          <option value="BNE">Brisbane (BNE)</option>
        </select>
      </div>

      <div className="form-group">
        <label htmlFor="destination">Destination Airport</label>
        <select
          id="destination"
          name="destination"
          value={preferences.destination}
          onChange={handleChange}
          required
        >
          <option value="MEL">Melbourne (MEL)</option>
          <option value="SYD">Sydney (SYD)</option>
          <option value="BNE">Brisbane (BNE)</option>
        </select>
      </div>

      {children}
      <div className="form-group">
        <label htmlFor="max_budget">Maximum Budget (AUD)</label>

        <input
          id="max_budget"
          type="number"
          name="max_budget"
          min="1"
          required
          value={preferences.max_budget}
          onChange={handleChange}
        />
      </div>

      <div className="form-group">
        <label htmlFor="earliest_departure">
          Earliest Departure
        </label>

        <input
          id="earliest_departure"
          type="time"
          name="earliest_departure"
          required
          value={preferences.earliest_departure}
          onChange={handleChange}
        />
      </div>

      <div className="form-group">
        <label htmlFor="latest_arrival">Latest Arrival</label>

        <input
          id="latest_arrival"
          type="time"
          name="latest_arrival"
          required
          value={preferences.latest_arrival}
          onChange={handleChange}
        />
      </div>

      <div className="form-group checkbox-group">
        <label htmlFor="allow_overnight_flights">
          Allow Overnight Flights
        </label>

        <input
          id="allow_overnight_flights"
          type="checkbox"
          name="allow_overnight_flights"
          checked={preferences.allow_overnight_flights}
          onChange={handleChange}
        />
      </div>
      <div className="form-group value-time-group">
        <div className="value-time-heading">
          <label htmlFor="value_of_time">
            Value of Travel Time
          </label>

          <span className="optional-label">(Optional)</span>

          <span className="value-time-tooltip">
            <button
              type="button"
              className="value-time-help"
              aria-label="Explain value of travel time"
              aria-describedby="value-time-explanation"
            >
              <CircleHelp size={17} />
            </button>

            <span
              id="value-time-explanation"
              className="value-time-tooltip-text"
              role="tooltip"
            >
              The default A$10.58/hour is calculated as 40% of
              Australia's national minimum hourly wage. This is a
              modelling assumption, not an official standard.
            </span>
          </span>
        </div>

        <div className="value-time-field">
          <span className="value-time-prefix">A$</span>

          <input
            id="value_of_time"
            type="number"
            name="value_of_time"
            min="0.01"
            max="100"
            step="0.01"
            placeholder="10.58"
            value={preferences.value_of_time}
            onChange={handleChange}
          />

          <span className="value-time-suffix">/ hour</span>
        </div>

        <small className="value-time-hint">
          Leave blank to use the default value of A$10.58 per hour.
        </small>
      </div>
      <div className="search-demo-notice" role="note">
        <div className="search-demo-title">
          <span aria-hidden="true">ⓘ</span>
          <strong>
            {preferences.search_mode === "demo"
              ? "Demo Mode"
              : "Live Mode"}
          </strong>
        </div>

        <p>
          {preferences.search_mode === "demo"
            ? "Using sample flight and accommodation data. Demo trips cannot be booked."
            : explore
              ? "Calendar fares are estimates. Choose a date pair to search flights and hotels."
              : "Searching real flight and hotel listings. Prices are estimates and may change. Bookings are not available directly through this website."}
        </p>
      </div>
    </>
  );
}
