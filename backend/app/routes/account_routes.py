from flask import Blueprint, request, jsonify
from app.services.account_service import (
    get_all_accounts, get_dashboard_stats, set_account_blocked, get_account_by_id,
)

account_bp = Blueprint("account", __name__)


@account_bp.route("/api/accounts", methods=["GET"])
def list_accounts():
    """
    Returns all analyzed accounts.
    Query params:
      ?flagged=true      - only return flagged accounts
      ?platform=instagram - only return accounts for that platform
    """
    flagged_only = request.args.get("flagged", "false").lower() == "true"
    platform = request.args.get("platform")
    accounts = get_all_accounts(flagged_only=flagged_only, platform=platform)
    return jsonify(accounts), 200


@account_bp.route("/api/dashboard/stats", methods=["GET"])
def dashboard_stats():
    """Returns summary stats for the admin dashboard."""
    stats = get_dashboard_stats()
    return jsonify(stats), 200


@account_bp.route("/api/accounts/<int:account_id>/block", methods=["POST"])
def block_account(account_id):
    """Blocks an account (auto-flagging follow-through / manual moderator action)."""
    account = get_account_by_id(account_id)
    if not account:
        return jsonify({"error": "Account not found"}), 404
    account = set_account_blocked(account_id, True)
    return jsonify(account.to_dict()), 200


@account_bp.route("/api/accounts/<int:account_id>/unblock", methods=["POST"])
def unblock_account(account_id):
    """Reverses a block decision."""
    account = get_account_by_id(account_id)
    if not account:
        return jsonify({"error": "Account not found"}), 404
    account = set_account_blocked(account_id, False)
    return jsonify(account.to_dict()), 200
