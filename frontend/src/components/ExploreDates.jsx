import { useEffect, useRef, useState } from "react";
import TravelFields from "./TravelFields";
import RecommendationResults from "./RecommendationResults";
import { defaultPreferences, updatePreference, postSearch, requestRecommendations } from "../utils/search";

const initial = {
  ...defaultPreferences,
  available_from: "2026-11-10",
  available_until: "2026-11-23",
  trip_days: 4,
};

function candidateCount({ available_from, available_until, trip_days }) {
  const days = (Date.parse(available_until) - Date.parse(available_from)) / 86400000 + 1;
  if (!Number.isInteger(trip_days) || trip_days < 2 || trip_days > days || days > 14) return 0;
  return Math.max(0, days - trip_days + 1) || 0;
}

function formatDate(value) {
  return new Date(value).toLocaleDateString("en-AU", { day: "numeric", month: "short", timeZone: "UTC" });
}

function FareChart({ candidates, onSelect }) {
  const prices = candidates.map(({ price }) => price).filter(price => price > 0);
  const lowest = Math.min(...prices);
  const highest = Math.max(...prices);
  return (
    <section className="fare-chart" aria-label="Estimated return airfare (AUD)">
      <h2>Estimated return airfare (AUD)</h2>
      {!prices.length && <p role="status">No fares available. Try different dates or airports.</p>}
      <div className="fare-scroll">
        {candidates.map(pair => {
          const { departure_date, return_date, price } = pair;
          const departure = formatDate(departure_date);
          const returning = formatDate(return_date);
          const cheapest = price === lowest;
          return (
            <button
              key={departure_date}
              type="button"
              disabled={price == null}
              className={cheapest ? "lowest-fare" : ""}
              onClick={() => onSelect(pair)}
              aria-label={`${departure} – ${returning}, ${price == null ? "Unavailable" : `A$ ${price}`}${cheapest ? ", lowest fare" : ""}`}
            >
              <span className="fare-column">
                <strong>{price == null ? "Unavailable" : `A$${price}`}</strong>
                <span className="fare-bar" aria-hidden="true" style={{ height: price ? `${100 * price / highest}px` : 0 }} />
              </span>
              <span className="fare-dates"><span>{departure} –</span><span>{returning}</span></span>
            </button>
          );
        })}
      </div>
    </section>
  );
}

export default function ExploreDates() {
  const [form, setForm] = useState(initial);
  const [calendar, setCalendar] = useState(null);
  const [details, setDetails] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const active = useRef(null);
  const cache = useRef(new Map());
  const resultsRegion = useRef(null);
  const count = candidateCount(form);

  useEffect(() => () => active.current?.abort(), []);

  useEffect(() => {
    if (calendar || error || loading) {
      resultsRegion.current?.focus();
    }
  }, [calendar, details, error, loading]);

  function reset() {
    active.current?.abort();
    active.current = null;
    cache.current.clear();
    setLoading(false);
    setError("");
    setCalendar(null);
    setDetails(null);
  }

  function handleChange(event) {
    reset();
    updatePreference(event, setForm);
  }

  async function runSearch(search) {
    if (active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setError("");
    setLoading(true);
    try {
      await search(controller.signal);
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure.message);
    } finally {
      if (active.current === controller) {
        active.current = null;
        setLoading(false);
      }
    }
  }

  function submit(event) {
    event.preventDefault();
    if (active.current) return;
    reset();
    const { search_mode, origin, destination, available_from, available_until, trip_days, ...rest } = form;
    const availability = { available_from, available_until, trip_days };
    if (!count) return setError("Choose 2–14 available days and a trip that fits within them.");
    if (origin === destination) return setError("Origin and destination must be different.");
    if (search_mode === "demo" && (origin !== "MEL" || destination !== "SYD")) {
      return setError("Demo Mode supports MEL to SYD only.");
    }
    if (search_mode === "live" && available_from < new Date().toLocaleDateString("sv-SE")) {
      return setError("Live availability cannot start in the past.");
    }
    runSearch(async signal => {
      const route = { search_mode, origin, destination };
      const data = await postSearch("calendar", { ...route, ...availability }, signal);
      if (signal.aborted) return;
      if (data?.currency !== "AUD" || !Array.isArray(data.candidates)) {
        throw new Error("Unexpected calendar response.");
      }
      setCalendar({ candidates: data.candidates, preferences: { ...route, ...rest, availability } });
    });
  }

  function selectPair({ departure_date, return_date }) {
    if (active.current) return;
    const payload = { ...calendar.preferences, departure_date, return_date };
    const key = JSON.stringify(payload);
    setError("");
    setDetails({ key, results: cache.current.get(key) });
    if (cache.current.has(key)) return;
    runSearch(async signal => {
      const results = await requestRecommendations(payload, signal);
      if (signal.aborted) return;
      cache.current.set(key, results);
      setDetails({ key, results });
    });
  }

  function backToCalendar() {
    active.current?.abort();
    active.current = null;
    setLoading(false);
    setError("");
    setDetails(null);
  }

  return (
    <div className="search-page-container explore-page">
      <div className="form-container">
        <h1>Explore Dates</h1>
        <p>Compare return fares within a 14-day window, then choose dates for your trip.</p>
        <form onSubmit={submit}>
          <TravelFields preferences={form} handleChange={handleChange} explore>
            <div className="availability-fields">
              <div className="form-group">
                <label htmlFor="available_from">Available from</label>
                <input id="available_from" name="available_from" type="date" required
                  value={form.available_from} onChange={handleChange} />
              </div>
              <div className="form-group">
                <label htmlFor="available_until">Available until</label>
                <input id="available_until" name="available_until" type="date" required
                  min={form.available_from} value={form.available_until} onChange={handleChange} />
              </div>
              <div className="form-group">
                <label htmlFor="trip_days">Trip duration (days)</label>
                <input id="trip_days" name="trip_days" type="number" required min="2" max="14"
                  value={form.trip_days} onChange={handleChange} />
              </div>
            </div>
            <div className="candidate-count" role="status">
              {count ? `${count} possible date ${count === 1 ? "pair" : "pairs"}` : "Choose 2–14 available days and a trip that fits."}
            </div>
          </TravelFields>
          <button type="submit" className="find-trip-button" disabled={loading || !count}>
            Compare Dates
          </button>
        </form>
      </div>
      <div className="results-container" ref={resultsRegion} tabIndex={-1}>
        {details && (
          <button type="button" className="back-button" onClick={backToCalendar}>
            Back to date comparison
          </button>
        )}
        {loading && <div role="status">{details ? "Finding trips…" : "Checking calendar fares…"}</div>}
        {error && (
          <div className="search-feedback error-feedback" role="alert">
            {error} {!details && <a href="/">Try Exact Dates</a>}
          </div>
        )}
        {calendar && !details && <FareChart candidates={calendar.candidates} onSelect={selectPair} />}
        {details?.results && <RecommendationResults key={details.key} results={details.results} />}
      </div>
    </div>
  );
}
