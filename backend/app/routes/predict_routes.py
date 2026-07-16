from flask import Blueprint, request, jsonify
from app.services.prediction_service import predict, PLATFORM_CONFIG
from app.services.account_service import save_account

predict_bp = Blueprint("predict", __name__)


@predict_bp.route("/api/predict", methods=["POST"])
def predict_account():
    """
    Expects JSON body with a "platform" field ("instagram" or "twitter")
    plus that platform's fields. Example for Instagram:
    {
      "platform": "instagram",
      "username": "john_doe123",
      "has_profile_picture": false,
      "is_private": true,
      "username_length": 10,
      "username_digit_count": 5,
      "bio_length": 3,
      "media_count": 0,
      "follower_count": 25,
      "following_count": 1937
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    platform = data.get("platform")
    if platform not in PLATFORM_CONFIG:
        return jsonify({"error": f"platform must be one of {list(PLATFORM_CONFIG.keys())}"}), 400

    try:
        result = predict(platform, data)
        account = save_account(platform, data, result)
        return jsonify({
            "is_fake": result["is_fake"],
            "confidence": result["confidence"],
            "flagged": account.flagged,
            "report": result["report"],
            "account": account.to_dict(),
        }), 200
    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Prediction failed: {str(e)}"}), 500
