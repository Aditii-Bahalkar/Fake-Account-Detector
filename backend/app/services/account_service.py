import json
from app.database import get_connection
from app.models.account import Account
from app.config import FLAG_THRESHOLD, BLOCK_THRESHOLD


def save_account(platform: str, data: dict, prediction: dict) -> Account:
    """Saves a submitted account + its prediction result to the database.

    Auto-flagging happens at FLAG_THRESHOLD confidence. Auto-blocking (the
    account is immediately marked blocked, not just flagged for review)
    happens at the stricter BLOCK_THRESHOLD confidence.
    """
    flagged = prediction["is_fake"] and prediction["confidence"] >= FLAG_THRESHOLD
    blocked = prediction["is_fake"] and prediction["confidence"] >= BLOCK_THRESHOLD

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO accounts (
            platform, username, input_data_json, is_fake, confidence, flagged, blocked, report_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        platform,
        data.get("username", "unknown"),
        json.dumps(data),
        1 if prediction["is_fake"] else 0,
        prediction["confidence"],
        1 if flagged else 0,
        1 if blocked else 0,
        json.dumps(prediction.get("report", {})),
    ))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    return get_account_by_id(new_id)


def set_account_blocked(account_id: int, blocked: bool) -> Account:
    """Manually block or unblock an account (e.g. a reviewer overriding
    or confirming the auto-flag from the dashboard)."""
    conn = get_connection()
    conn.execute("UPDATE accounts SET blocked = ? WHERE id = ?", (1 if blocked else 0, account_id))
    conn.commit()
    conn.close()
    return get_account_by_id(account_id)


def get_account_by_id(account_id: int) -> Account:
    conn = get_connection()
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    conn.close()
    return Account(row) if row else None


def get_all_accounts(flagged_only: bool = False, platform: str = None) -> list:
    conn = get_connection()
    query = "SELECT * FROM accounts"
    conditions = []
    params = []

    if flagged_only:
        conditions.append("flagged = 1")
    if platform:
        conditions.append("platform = ?")
        params.append(platform)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY created_at DESC"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [Account(row).to_dict() for row in rows]


def get_dashboard_stats() -> dict:
    conn = get_connection()
    total = conn.execute("SELECT COUNT(*) AS c FROM accounts").fetchone()["c"]
    flagged = conn.execute("SELECT COUNT(*) AS c FROM accounts WHERE flagged = 1").fetchone()["c"]
    blocked = conn.execute("SELECT COUNT(*) AS c FROM accounts WHERE blocked = 1").fetchone()["c"]
    fake = conn.execute("SELECT COUNT(*) AS c FROM accounts WHERE is_fake = 1").fetchone()["c"]
    conn.close()
    return {
        "total_accounts": total,
        "flagged_accounts": flagged,
        "blocked_accounts": blocked,
        "fake_predicted": fake,
        "real_predicted": total - fake,
    }
