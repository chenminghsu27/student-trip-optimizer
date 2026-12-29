import { useState } from "react";
import "./App.css";
import RecommendationResults from "./components/RecommendationResults";
import TravelFields from "./components/TravelFields";
import ExploreDates from "./components/ExploreDates";
import { defaultPreferences, updatePreference, requestRecommendations } from "./utils/search";
import "./components/ExploreDates.css";
// ------------------------------------------
// Student Trip Optimizer
// Allow users to enter their travel
// preferences before searching for trips.
// ------------------------------------------

function App() {
  // ------------------------------------------
  // Application State
  // ------------------------------------------

  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState(null);
  const [preferences, setPreferences] = useState({
    ...defaultPreferences,
    departure_date: "2026-11-10",
    return_date: "2026-11-13",
  });
  const explore = window.location.pathname.replace(/\/$/, "") === "/explore";

  // ------------------------------------------
  // Handle Input Changes
  // ------------------------------------------

  function handleChange(event) {
    updatePreference(event, setPreferences);
  }

  // ------------------------------------------
  // Handle Form Submission
  // ------------------------------------------

  // ------------------------------------------
  // Handle Form Submission
  //
  // Send travel preferences to FastAPI
  // and receive recommendations.
  // ------------------------------------------

  async function handleSubmit(event) {
    event.preventDefault();
    // ------------------------------------------
    // Validate User Input
    // ------------------------------------------

    const budget = Number(preferences.max_budget);

    if (
      preferences.max_budget === "" ||
      !Number.isFinite(budget) ||
      budget <= 0
    ) {
      setError("Please enter a valid budget greater than 0.");
      setResults(null);
      return;
    }
    const customValueOfTime = preferences.value_of_time;

    if (
      customValueOfTime !== "" &&
      (!Number.isFinite(Number(customValueOfTime)) ||
        Number(customValueOfTime) <= 0 ||
        Number(customValueOfTime) > 100)
    ) {
      setError("Value of Time must be greater than 0 and at most A$100/hour.");
      setResults(null);
      return;
    }

    if (preferences.origin === preferences.destination) {
      setError("Origin and destination must be different.");
      setResults(null);
      return;
    }

    if (
      !preferences.departure_date ||
      !preferences.return_date ||
      preferences.return_date <= preferences.departure_date
    ) {
      setError("Return date must be after departure date.");
      setResults(null);
      return;
    }

    const isDemoSearch =
      preferences.origin === "MEL" &&
      preferences.destination === "SYD" &&
      preferences.departure_date === "2026-11-10" &&
      preferences.return_date === "2026-11-13";

    if (preferences.search_mode === "demo" && !isDemoSearch) {
      setError(
        "Demo Mode currently supports only MEL → SYD, " +
          "10–13 November 2026. Switch to Live Mode to search other dates.",
      );
      setResults(null);
      return;
    }

    // Live Mode only supports future travel dates.
    const today = new Date();
    const localToday = [
      today.getFullYear(),
      String(today.getMonth() + 1).padStart(2, "0"),
      String(today.getDate()).padStart(2, "0"),
    ].join("-");

    if (
      preferences.search_mode === "live" &&
      preferences.departure_date < localToday
    ) {
      setError("Live Mode cannot search for past departure dates.");
      setResults(null);
      return;
    }

    // ------------------------------------------
    // Reset Search State
    // ------------------------------------------

    setLoading(true);
    setError("");
    setResults(null);

    try {
      // Keep the same API URL and request payload
      // that worked in V6.2.

      const data = await requestRecommendations(preferences);

      setResults(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong. Please try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  // ------------------------------------------
  // Render Application
  // ------------------------------------------

  return (
    <div className="app">
      <header className="navbar">
        <h2>✈ Student Trip Optimizer</h2>
        <nav className="trip-navigation" aria-label="Trip planning">
          <a href="/" aria-current={!explore ? "page" : undefined}>Plan a Trip</a>
          <span aria-hidden="true">|</span>
          <a href="/explore" aria-current={explore ? "page" : undefined}>Explore Dates</a>
        </nav>
      </header>

      <main className="hero">
        {explore ? <ExploreDates /> : !showForm ? (
          <div className="hero-content">
            <span className="badge">Travel Smarter, Spend Less</span>

            <h1>Find Your Perfect Trip</h1>

            <p>
              Compare flights and accommodation based on your budget, travel
              time, and personal preferences.
            </p>

            <button className="start-button" onClick={() => setShowForm(true)}>
              Get Started
            </button>
          </div>
        ) : (
          <>
            <div className="search-page-container">
              <div className="form-container">
                <h1>Travel Preferences</h1>

                <p>Tell us what matters most to you.</p>

                <form onSubmit={handleSubmit}>
                  <TravelFields preferences={preferences} handleChange={handleChange}>
                    <div className="form-group">
                      <label htmlFor="departure_date">Departure Date</label>
                      <input
                        id="departure_date"
                        type="date"
                        name="departure_date"
                        value={preferences.departure_date}
                        onChange={handleChange}
                        required
                      />
                    </div>

                    <div className="form-group">
                      <label htmlFor="return_date">Return Date</label>
                      <input
                        id="return_date"
                        type="date"
                        name="return_date"
                        min={preferences.departure_date}
                        value={preferences.return_date}
                        onChange={handleChange}
                        required
                      />
                    </div>
                  </TravelFields>

                  <button
                    type="submit"
                    className="find-trip-button"
                    disabled={loading}
                    aria-busy={loading}
                  >
                    {loading ? "Finding Trips..." : "Find My Trip"}
                  </button>

                  <button
                    type="button"
                    className="back-button"
                    onClick={() => setShowForm(false)}
                  >
                    Back
                  </button>
                </form>
                {/* ------------------------------------------
                Search Feedback
            ------------------------------------------ */}

                {loading && (
                  <div className="search-feedback" role="status">
                    <span className="loading-spinner" aria-hidden="true" />
                    <div>
                      <strong>Finding your best trips...</strong>
                      <p>Comparing prices, flight times and travel value.</p>
                    </div>
                  </div>
                )}

                {error && (
                  <div className="search-feedback error-feedback" role="alert">
                    <strong>Something went wrong</strong>
                    <p>{error}</p>
                    <p>Please try again or check your connection.</p>
                  </div>
                )}
              </div>
              {!loading && !error && results && (
                <div className="results-container">
                  <RecommendationResults results={results} />
                </div>
              )}
            </div>
          </>
        )}
      </main>

      <footer className="footer">
        <p>© 2026 Student Trip Optimizer</p>
      </footer>
    </div>
  );
}

export default App;
