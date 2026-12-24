import { useState } from "react";
import "./RecommendationSummary.css";
import TripList from "./TripList";

function RecommendationSummary({ options, selected, onSelect }) {
  const [showExplanation, setShowExplanation] = useState(false);

  if (!selected) return null;

  return (
    <section className="recommendation-summary" aria-label="Recommended trips">
      <h2>Recommended Trip</h2>

      <div
        className="recommendation-tabs"
        role="group"
        aria-label="Recommendation type"
      >
        {options.map((category) => (
          <button
            key={category.id}
            type="button"
            className={
              selected.id === category.id
                ? "recommendation-tab active"
                : "recommendation-tab"
            }
            aria-pressed={selected.id === category.id}
            onClick={() => {
              onSelect(category.id);
              setShowExplanation(false);
            }}
          >
            {category.title}
          </button>
        ))}
      </div>

      <TripList
        key={selected.id}
        trips={[selected.trip]}
        recommendation={{
          label: selected.title,
          action: (
            <button
              type="button"
              className="recommendation-explanation-toggle"
              aria-expanded={showExplanation}
              onClick={() => setShowExplanation((previous) => !previous)}
            >
              How was this selected?
            </button>
          ),
          explanation: showExplanation && (
            <p className="recommendation-explanation">{selected.explanation}</p>
          ),
        }}
      />
    </section>
  );
}

export default RecommendationSummary;
