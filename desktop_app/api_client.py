"""
Thin wrapper around the Flask backend API. Mirrors frontend/js/api.js.
"""

import requests

API_BASE_URL = "http://127.0.0.1:5000"
TIMEOUT = 10


class APIError(Exception):
    pass


def predict_account(payload: dict) -> dict:
    try:
        response = requests.post(f"{API_BASE_URL}/api/predict", json=payload, timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        raise APIError(
            "Could not connect to the backend server. "
            "Make sure it's running (python run.py in the backend/ folder)."
        )

    if not response.ok:
        try:
            error_msg = response.json().get("error", "Prediction request failed")
        except Exception:
            error_msg = "Prediction request failed"
        raise APIError(error_msg)

    return response.json()


def fetch_accounts(flagged_only: bool = False, platform: str = "") -> list:
    params = {}
    if flagged_only:
        params["flagged"] = "true"
    if platform:
        params["platform"] = platform

    try:
        response = requests.get(f"{API_BASE_URL}/api/accounts", params=params, timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        raise APIError("Could not connect to the backend server.")

    if not response.ok:
        raise APIError("Failed to fetch accounts")

    return response.json()


def fetch_dashboard_stats() -> dict:
    try:
        response = requests.get(f"{API_BASE_URL}/api/dashboard/stats", timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        raise APIError("Could not connect to the backend server.")

    if not response.ok:
        raise APIError("Failed to fetch dashboard stats")

    return response.json()


def block_account(account_id: int) -> dict:
    try:
        response = requests.post(f"{API_BASE_URL}/api/accounts/{account_id}/block", timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        raise APIError("Could not connect to the backend server.")
    if not response.ok:
        raise APIError("Failed to block account")
    return response.json()


def unblock_account(account_id: int) -> dict:
    try:
        response = requests.post(f"{API_BASE_URL}/api/accounts/{account_id}/unblock", timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        raise APIError("Could not connect to the backend server.")
    if not response.ok:
        raise APIError("Failed to unblock account")
    return response.json()


def fetch_model_metrics(platform: str) -> dict:
    """platform: 'instagram' or 'twitter'."""
    try:
        response = requests.get(f"{API_BASE_URL}/api/model/metrics/{platform}", timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        raise APIError("Could not connect to the backend server.")

    if not response.ok:
        try:
            error_msg = response.json().get("error", "Failed to fetch model metrics")
        except Exception:
            error_msg = "Failed to fetch model metrics"
        raise APIError(error_msg)

    return response.json()
