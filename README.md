# Fake Social Media Account Detector

ML-powered tool that flags fake/spam accounts on **Instagram** and **Twitter/X**,
trained on real, published research datasets (not synthetic data).

## Project Structure
```
fake-account-detector/
├── backend/
│   ├── app/
│   │   ├── ml/
│   │   │   ├── instagram/   Instagram model, preprocessing, training, explainability
│   │   │   └── twitter/     Twitter model, preprocessing, training, explainability
│   │   ├── routes/          Flask API endpoints
│   │   ├── services/        Business logic (prediction, DB access)
│   │   └── models/          DB row -> object mapping
│   └── data/raw/            Real training datasets (Instagram + Twitter)
├── desktop_app/              Python GUI (customtkinter) - same look as frontend/
└── frontend/                 Plain HTML/CSS/JS UI with a platform selector
```

## Datasets Used

| Platform | Dataset | Size | Source |
|---|---|---|---|
| Instagram | InstaFake Dataset (Akyon & Kalfaoglu, 2019) | 994 real + 200 fake | github.com/fcakyon/instafake-dataset |
| Twitter/X | Cresci et al. genuine accounts + fake followers | 1,481 real + 1,337 fake | Classic academic bot-detection dataset |

**Important note on the Twitter dataset:** its "fake" accounts are purchased
*fake followers* — old, largely inactive accounts bought in bulk to inflate
someone's follower count. This is a different archetype than a "spam bot"
that posts constantly. As a result, the Twitter model treats **low** posting
activity and **low** follower counts as suspicious signals, not high activity.
The Instagram model has no such caveat.

## Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

python -m pip install --upgrade pip
pip install -r requirements.txt

# Train both models (creates app/ml/instagram/model.pkl and app/ml/twitter/model.pkl)
python -m app.ml.instagram.train
python -m app.ml.twitter.train

# Start the server
python run.py
```

Backend runs at **http://127.0.0.1:5000**

## Frontend Setup

Two options — pick one:

### Option A: Desktop App (Python GUI)
```bash
cd desktop_app
pip install -r requirements.txt
python main.py
```
Make sure the backend is running first. The app has an "Analyze Account" tab
and a "Dashboard" tab, styled to match the original web UI (dark theme,
purple accents). Windows Python installs normally include `tkinter` already;
if you get a `tkinter` import error, reinstall Python from python.org and
make sure "tcl/tk and IDLE" is checked during setup.

### Option B: Web UI (HTML/CSS/JS)
Open `frontend/index.html` in your browser, or use the VS Code "Live Server"
extension.

Both talk to the same backend API, so pick whichever you prefer — the
desktop app is generally more impressive for a resume demo since it's a
real standalone application rather than a browser page.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/predict` | Analyze an account (body must include `"platform": "instagram"` or `"twitter"`), returns fake/real + confidence + full investigation report, saves to DB |
| GET | `/api/accounts` | List all analyzed accounts (`?flagged=true`, `?platform=instagram`) |
| GET | `/api/dashboard/stats` | Summary stats for the dashboard |
| GET | `/api/model/metrics/<platform>` | Model performance: accuracy, precision, recall, F1, ROC-AUC, confusion matrix, feature importances (from `train.py`) |
| POST | `/api/accounts/<id>/block` | Marks an account as blocked |
| POST | `/api/accounts/<id>/unblock` | Reverses a block decision |

## What's New

- **Auto-Blocking** - beyond auto-flagging, accounts predicted fake with confidence ≥ `BLOCK_THRESHOLD` (85%, see `config.py`) are automatically **blocked**, not just flagged for review. Flagged-but-not-blocked accounts can be manually blocked/unblocked from the Dashboard ("Block Selected" button) or right after analyzing them ("Block Account" button on the report).
- **Visual Reports** - the Analyze page now shows a verdict donut chart (Fake % vs Real %) and a risk gauge alongside the existing risk meter bar. The Dashboard shows a Fake-vs-Real distribution pie chart plus a confusion-matrix heatmap next to the existing numeric confusion matrix table.
- **PDF Report Export** - after analyzing an account, click "Download PDF Report" to save a full investigation report (verdict, confidence donut, profile/behavior findings, spam analysis, fake news indicators, and summary) as a PDF you can share or archive.
- **Home Page** - the desktop app now opens on a landing/overview screen describing the tool, with buttons to jump straight into the analyzer or the dashboard.
- **New color theme** - the UI moved off the generic dark-navy/purple look to an ink/amber/teal palette (see `desktop_app/theme.py`), used consistently across the UI and the embedded charts.

## AI Investigator Features

Each `/api/predict` call now returns a full investigation report, not just a
verdict:

- **Profile Analysis** - profile picture, username pattern, bio, and account age (`account_age_days`, optional)
- **Behavior Analysis** - existing follower/posting checks plus optional deeper signals: `posts_per_day`, `avg_time_between_posts_minutes`, `external_link_pct`, `duplicate_post_pct`, `spam_keyword_count`
- **Spam Analysis** - simple 0-4 spam score from `spam_links_count`, `spam_keyword_count`, `duplicate_post_pct`, `repeated_hashtags`
- **Fake News Indicators** - Low/Medium/High risk from `suspicious_urls`, `sensational_keywords`, `mass_reposting`, `copy_pasted_content`
- **Top Reasons Behind Prediction** - rule-based explanations, with an ML feature-importance fallback so a FAKE verdict is never shown with 0 supporting signals
- **Risk Score / Risk Meter** - single 0-100 score blending ML confidence with all rule-based signals above
- **Auto Flagging** - `status: "FLAGGED"` when `is_fake` and confidence ≥ 70% (see `FLAG_THRESHOLD` in `config.py`)

All new fields above are **optional** - existing `/api/predict` payloads without
them keep working exactly as before. The ML models themselves are unchanged
(Instagram/Twitter `model.pkl` still use their original trained features);
everything new is layered on as rule-based investigation around the existing
prediction, per the project's "don't retrain unless the dataset supports it"
guidance. The one exception: Twitter's model already included `account_age_days`
and `posts_per_day` as trained features (see `ml/twitter/train.py`).

## Model Performance

Every time you run `python -m app.ml.<platform>.train`, it now also writes
`app/ml/<platform>/metrics.json` with accuracy, precision, recall, F1-score,
ROC-AUC, a confusion matrix, and feature importances - served via
`GET /api/model/metrics/<platform>` and shown in the Dashboard's
**Model Performance** section (desktop app).

## Retraining on Different/Updated Data

Each platform's training script (`app/ml/<platform>/train.py`) reads from
`data/raw/<platform>/` and is self-contained. To retrain with more data,
replace the files in that folder (keeping the same format) and rerun the
matching `train.py`.
