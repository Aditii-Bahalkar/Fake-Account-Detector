const platformSelect = document.getElementById("platform");
const instagramFields = document.getElementById("instagram-fields");
const twitterFields = document.getElementById("twitter-fields");
const form = document.getElementById("account-form");
const resultBox = document.getElementById("result");
const reportBox = document.getElementById("report");
const reportProfile = document.getElementById("report-profile");
const reportBehavior = document.getElementById("report-behavior");
const reportSummary = document.getElementById("report-summary");

platformSelect.addEventListener("change", () => {
  const isInstagram = platformSelect.value === "instagram";
  instagramFields.classList.toggle("hidden", !isInstagram);
  twitterFields.classList.toggle("hidden", isInstagram);
  resultBox.className = "result-box hidden";
  reportBox.className = "report-box hidden";
});

function buildInstagramPayload(username) {
  return {
    platform: "instagram",
    username,
    has_profile_picture: document.getElementById("has_profile_picture").value === "true",
    is_private: document.getElementById("is_private").value === "true",
    username_length: Number(document.getElementById("username_length").value),
    username_digit_count: Number(document.getElementById("username_digit_count").value),
    bio_length: Number(document.getElementById("ig_bio_length").value),
    media_count: Number(document.getElementById("media_count").value),
    follower_count: Number(document.getElementById("ig_follower_count").value),
    following_count: Number(document.getElementById("ig_following_count").value),
  };
}

function buildTwitterPayload(username) {
  return {
    platform: "twitter",
    username,
    has_profile_picture: document.getElementById("tw_has_profile_picture").value === "true",
    bio_length: Number(document.getElementById("tw_bio_length").value),
    account_age_days: Number(document.getElementById("account_age_days").value),
    statuses_count: Number(document.getElementById("statuses_count").value),
    follower_count: Number(document.getElementById("tw_follower_count").value),
    following_count: Number(document.getElementById("tw_following_count").value),
    listed_count: Number(document.getElementById("listed_count").value),
  };
}

function renderSignalList(container, findings) {
  container.innerHTML = findings.map(f => `
    <li class="${f.suspicious ? "signal-suspicious" : "signal-normal"}">
      <span class="signal-icon">${f.suspicious ? "⚠️" : "✅"}</span>
      ${f.message}
    </li>
  `).join("");
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const username = document.getElementById("username").value.trim();
  const payload = platformSelect.value === "instagram"
    ? buildInstagramPayload(username)
    : buildTwitterPayload(username);

  resultBox.className = "result-box hidden";
  reportBox.className = "report-box hidden";
  resultBox.textContent = "Analyzing...";
  resultBox.className = "result-box";

  try {
    const data = await predictAccount(payload);

    const verdict = data.is_fake ? "FAKE" : "REAL";
    const confidencePct = (data.confidence * 100).toFixed(1);
    const flagText = data.flagged ? " — Auto-flagged 🚩" : "";
    const platformLabel = platformSelect.value === "instagram" ? "Instagram" : "Twitter/X";

    resultBox.textContent = `[${platformLabel}] Verdict: ${verdict} (${confidencePct}% confidence)${flagText}`;
    resultBox.className = `result-box ${data.is_fake ? "fake" : "real"}`;

    if (data.report) {
      renderSignalList(reportProfile, data.report.profile_analysis);
      renderSignalList(reportBehavior, data.report.behavior_tracking);
      reportSummary.textContent = data.report.verdict_summary;
      reportBox.className = "report-box";
    }
  } catch (err) {
    resultBox.textContent = `Error: ${err.message}`;
    resultBox.className = "result-box fake";
  }
});
