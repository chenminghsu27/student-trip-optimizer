const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export const defaultPreferences = {
  search_mode: "demo",
  adults: 1,
  origin: "MEL",
  destination: "SYD",
  max_budget: 500,
  earliest_departure: "07:00",
  latest_arrival: "23:00",
  allow_overnight_flights: false,
  travel_style: "balanced",
  value_of_time: "",
};

export function updatePreference(event, setPreferences) {
  const { name, value, type, checked } = event.target;
  const next = type === "checkbox" ? checked : type === "number" && value !== "" ? Number(value) : value;
  setPreferences((previous) => ({ ...previous, [name]: next }));
}

export async function postSearch(path, payload, signal) {
  const response = await fetch(`${API_BASE_URL}/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    throw new Error(typeof detail === "string" ? detail : `Unable to get ${path} (${response.status}).`);
  }
  return data;
}

export async function requestRecommendations(preferences, signal) {
  const data = await postSearch("recommendations", {
    ...preferences,
    adults: 1,
    travel_style: "balanced",
    max_budget: Number(preferences.max_budget),
    value_of_time: preferences.value_of_time === "" ? null : Number(preferences.value_of_time),
  }, signal);
  if (data?.status !== "success") throw new Error("Unexpected API response.");
  return data;
}
