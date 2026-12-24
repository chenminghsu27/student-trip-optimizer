import { formatUsableHours } from "./formatTime.js";

export function formatPrice(value) {
  return Number.isFinite(value) ? `A$${value.toFixed(2)}` : "—";
}

function priceInCents(value) {
  return Math.round(Number(value.toFixed(2)) * 100);
}

function formatDelta(amount, higherIsBetter, formatAmount) {
  if (amount === 0) return null;
  return {
    favorable: higherIsBetter ? amount > 0 : amount < 0,
    text: `${amount > 0 ? "+" : "−"}${formatAmount(Math.abs(amount))}`,
  };
}

export function getTripDeltas(trip, baseline) {
  if (!baseline || trip.id === baseline.id) return null;

  const total = formatDelta(
    priceInCents(trip.price.total) - priceInCents(baseline.price.total),
    false,
    (cents) => formatPrice(cents / 100),
  );
  const time = formatDelta(
    Math.round(trip.travel.usableHours * 60) - Math.round(baseline.travel.usableHours * 60),
    true,
    (minutes) => formatUsableHours(minutes / 60),
  );
  const perHour = formatDelta(
    priceInCents(trip.price.perHour) - priceInCents(baseline.price.perHour),
    false,
    (cents) => `${formatPrice(cents / 100)} / hour`,
  );

  return { total, time, perHour };
}
