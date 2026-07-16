const tableBody = document.getElementById("accounts-table-body");
const flaggedToggle = document.getElementById("flagged-only-toggle");
const platformFilter = document.getElementById("platform-filter");

async function loadStats() {
  try {
    const stats = await fetchDashboardStats();
    document.getElementById("stat-total").textContent = stats.total_accounts;
    document.getElementById("stat-flagged").textContent = stats.flagged_accounts;
    document.getElementById("stat-fake").textContent = stats.fake_predicted;
    document.getElementById("stat-real").textContent = stats.real_predicted;
  } catch (err) {
    console.error(err);
  }
}

async function loadAccounts() {
  tableBody.innerHTML = `<tr><td colspan="8">Loading...</td></tr>`;
  try {
    const accounts = await fetchAccounts(flaggedToggle.checked, platformFilter.value);

    if (accounts.length === 0) {
      tableBody.innerHTML = `<tr><td colspan="8">No accounts found.</td></tr>`;
      return;
    }

    tableBody.innerHTML = accounts.map(acc => {
      const report = acc.report;
      const input = acc.input_data || {};
      const platformLabel = acc.platform === "instagram" ? "Instagram" : "Twitter/X";

      let whyCell = "-";
      if (report) {
        const allSignals = [...report.profile_analysis, ...report.behavior_tracking];
        const suspiciousMessages = allSignals.filter(s => s.suspicious).map(s => s.message).join(" | ");
        const tooltip = suspiciousMessages || "No suspicious signals found";
        whyCell = `<span class="badge ${report.suspicious_signals > 0 ? "flagged" : "not-flagged"}" title="${tooltip.replace(/"/g, "&quot;")}">${report.suspicious_signals}/${report.total_signals_checked} signals</span>`;
      }

      return `
      <tr>
        <td><span class="badge platform-${acc.platform}">${platformLabel}</span></td>
        <td>${acc.username}</td>
        <td>${input.follower_count ?? "-"}</td>
        <td>${input.following_count ?? "-"}</td>
        <td><span class="badge ${acc.is_fake ? "fake" : "real"}">${acc.is_fake ? "FAKE" : "REAL"}</span></td>
        <td>${(acc.confidence * 100).toFixed(1)}%</td>
        <td><span class="badge ${acc.flagged ? "flagged" : "not-flagged"}">${acc.flagged ? "Flagged" : "-"}</span></td>
        <td>${whyCell}</td>
      </tr>
    `;
    }).join("");
  } catch (err) {
    tableBody.innerHTML = `<tr><td colspan="8">Error loading accounts: ${err.message}</td></tr>`;
  }
}

flaggedToggle.addEventListener("change", loadAccounts);
platformFilter.addEventListener("change", loadAccounts);

loadStats();
loadAccounts();
