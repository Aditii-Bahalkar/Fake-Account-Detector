
FEATURE_NAMES = [
    "has_profile_picture",
    "bio_length",
    "account_age_days",
    "follower_count",
    "following_count",
    "posts_per_day",
    "listed_count",
]


def extract_features(data: dict) -> list:
    """
    data: dict coming from the request JSON, e.g.
        {
          "has_profile_picture": true,
          "bio_length": 40,
          "account_age_days": 900,
          "follower_count": 500,
          "following_count": 300,
          "statuses_count": 1200,
          "listed_count": 3
        }
    posts_per_day is derived from statuses_count / account_age_days.
    """
    account_age_days = max(float(data.get("account_age_days", 1)), 1)
    statuses_count = float(data.get("statuses_count", 0))
    posts_per_day = statuses_count / account_age_days

    return [
        1 if data.get("has_profile_picture") else 0,
        float(data.get("bio_length", 0)),
        account_age_days,
        float(data.get("follower_count", 0)),
        float(data.get("following_count", 0)),
        posts_per_day,
        float(data.get("listed_count", 0)),
    ]
