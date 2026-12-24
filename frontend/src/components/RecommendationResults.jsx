import { useState } from "react";
import { mapRecommendationResults, mapTrip } from "../utils/tripMapper";
import { CATEGORIES } from "../constants/recommendationCategories";
import RecommendationSummary from "./RecommendationSummary";
import TripList from "./TripList";

// ------------------------------------------
// Recommendation Results
//
// Display backend-selected recommendations
// and compare the top 50 eligible trips.
// ------------------------------------------

function RecommendationResults({ results }) {
  const [sortBy, setSortBy] = useState("recommended");
  const [selectedCategory, setSelectedCategory] = useState("best_balance");

  const { trips: mappedTrips, recommendations } =
    mapRecommendationResults(results);

  const options = CATEGORIES.map((category) => ({
    ...category,
    trip: mapTrip(recommendations[category.id], recommendations),
  })).filter((option) => option.trip);
  const selected =
    options.find((option) => option.id === selectedCategory) ?? options[0];
  const comparisonTrips = mappedTrips.filter((trip) => trip.id !== selected?.trip.id);

  // ------------------------------------------
  // Sort Trips
  // ------------------------------------------

  const sortedTrips = comparisonTrips.sort((a, b) => {
    switch (sortBy) {
      case "price":
        return a.price.total - b.price.total;

      case "hours":
        return b.travel.usableHours - a.travel.usableHours;

      case "value":
        return a.price.perHour - b.price.perHour;

      default:
        return a.ranking.weightedScore - b.ranking.weightedScore;
    }
  });

  const hasResults = mappedTrips.length > 0 || Boolean(selected);

  // ------------------------------------------
  // Render Results
  // ------------------------------------------

  return (
    <section className="recommendations-section">
      <div className="results-heading">
        <h2>Your Trip Recommendations</h2>

        <p>{comparisonTrips.length} travel options available for comparison.</p>
      </div>

      {!hasResults ? (
        <div className="empty-results" role="status">
          <h3>No matching trips found</h3>
          <p>
            Try adjusting your budget or flight times, or allow overnight
            flights. In Live Mode, you can also try different dates or airports.
          </p>
        </div>
      ) : (
        <>
          <RecommendationSummary
            options={options}
            selected={selected}
            onSelect={setSelectedCategory}
          />

          {comparisonTrips.length > 0 && (
            <>
              <div className="sorting-controls">
                <label htmlFor="sortBy">Sort By</label>

                <select
                  id="sortBy"
                  value={sortBy}
                  onChange={(event) => setSortBy(event.target.value)}
                >
                  <option value="recommended">Recommended</option>
                  <option value="price">Lowest Price</option>
                  <option value="hours">Most Travel Hours</option>
                  <option value="value">Best Cost per Hour</option>
                </select>
              </div>

              <TripList trips={sortedTrips} baseline={selected} />
            </>
          )}
        </>
      )}
    </section>
  );
}

export default RecommendationResults;
