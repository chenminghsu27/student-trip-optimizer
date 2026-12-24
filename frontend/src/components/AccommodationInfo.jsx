import { BedDouble } from "lucide-react";
import { formatPrice } from "../utils/tripPrices";

export default function AccommodationInfo({ trip }) {
  return (
    <div className="accommodation-info">
      <BedDouble size={18} aria-hidden="true" />
      <div>
        <div className="accommodation-name">{trip.accommodation.name}</div>
        <div className="accommodation-nightly">
          <strong>{formatPrice(trip.price.perNight)}</strong> / night
        </div>
      </div>
    </div>
  );
}
