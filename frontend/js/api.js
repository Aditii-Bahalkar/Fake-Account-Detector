// Base URL of the Flask backend. Update if you run it on a different port.
const API_BASE_URL = "http://127.0.0.1:5000";

/**
 * Sends account data to the backend for fake/real prediction.
 */
async function predictAccount(payload) {
  const response = await fetch(`${API_BASE_URL}/api/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.error || "Prediction request failed");
  }

  return response.json();
}

/**
 * Fetches all analyzed accounts, optionally filtered to flagged only and/or by platform.
 */
async function fetchAccounts(flaggedOnly = false, platform = "") {
  const params = new URLSearchParams();
  if (flaggedOnly) params.set("flagged", "true");
  if (platform) params.set("platform", platform);
  const query = params.toString() ? `?${params.toString()}` : "";

  const response = await fetch(`${API_BASE_URL}/api/accounts${query}`);
  if (!response.ok) throw new Error("Failed to fetch accounts");
  return response.json();
}

/**
 * Fetches dashboard summary stats.
 */
async function fetchDashboardStats() {
  const response = await fetch(`${API_BASE_URL}/api/dashboard/stats`);
  if (!response.ok) throw new Error("Failed to fetch dashboard stats");
  return response.json();
}
