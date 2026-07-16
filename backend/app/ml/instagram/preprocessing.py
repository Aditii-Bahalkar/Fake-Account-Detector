"""
Feature extraction for the Instagram fake-account model.
Trained on the InstaFake Dataset (Akyon & Kalfaoglu, 2019 - arxiv.org/pdf/1910.03090).

FEATURE ORDER MATTERS - must match train.py exactly.
"""

FEATURE_NAMES = [
    "user_has_profile_pic",
    "user_is_private",
    "username_length",
    "username_digit_count",
    "user_biography_length",
    "user_media_count",
    "user_follower_count",
    "user_following_count",
]


def extract_features(data: dict) -> list:
    """
    data: dict coming from the request JSON, e.g.
        {
          "has_profile_picture": true,
          "is_private": false,
          "username_length": 12,
          "username_digit_count": 3,
          "bio_length": 20,
          "media_count": 5,
          "follower_count": 100,
          "following_count": 300
        }
    """
    return [
        1 if data.get("has_profile_picture") else 0,
        1 if data.get("is_private") else 0,
        float(data.get("username_length", 0)),
        float(data.get("username_digit_count", 0)),
        float(data.get("bio_length", 0)),
        float(data.get("media_count", 0)),
        float(data.get("follower_count", 0)),
        float(data.get("following_count", 0)),
    ]
