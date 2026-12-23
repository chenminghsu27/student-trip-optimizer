import { PlaneTakeoff, PlaneLanding } from "lucide-react";
import FlightRoute from "./FlightRoute";
import AccommodationInfo from "./AccommodationInfo";
import { formatPrice } from "../utils/tripPrices";
import "./TripDetails.css";

function TripDetails({ trip }) {
  const flights = [
    {
      title: "Outbound Flight",
      data: trip.travel.outbound,
      Icon: PlaneTakeoff,
    },
    {
      title: "Return Flight",
      data: trip.travel.inbound,
      Icon: PlaneLanding,
    },
  ];

  return (
    <div className="expanded-trip-details">
      {flights.map(({ title, data, Icon }) => (
        <section className="trip-detail-block" key={title}>
          <h5 className="trip-detail-heading">
            <Icon size={20} strokeWidth={1.8} aria-hidden="true" />
            {title}
          </h5>
          <div className="flight-timeline">
            <FlightRoute flight={data} showDates />
            <div className="flight-fare">
              <strong>{formatPrice(data.price)}</strong>
            </div>
          </div>
        </section>
      ))}

      <section className="trip-detail-block">
        <h5>Accommodation</h5>
        <div className="hotel-row">
          <AccommodationInfo trip={trip} />
          <strong className="hotel-price">{formatPrice(trip.price.hotel)}</strong>
        </div>
      </section>

      <section className="trip-cost-block">
        <div className="cost-row">
          <span>Total flights</span>
          <strong>{formatPrice(trip.price.flights)}</strong>
        </div>

        <div className="cost-row">
          <span>Total accommodation</span>
          <strong>{formatPrice(trip.price.hotel)}</strong>
        </div>

        <div className="cost-row cost-total">
          <span>Total Trip Cost</span>
          <strong>{formatPrice(trip.price.total)}</strong>
        </div>
      </section>
    </div>
  );
}

export default TripDetails;
