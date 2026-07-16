import json


class Account:
    """Simple data class representing an account row from the database."""

    def __init__(self, row):
        self.id = row["id"]
        self.platform = row["platform"]
        self.username = row["username"]
        self.input_data = json.loads(row["input_data_json"])
        self.is_fake = bool(row["is_fake"])
        self.confidence = row["confidence"]
        self.flagged = bool(row["flagged"])
        self.blocked = bool(row["blocked"]) if "blocked" in row.keys() else False
        self.report_json = row["report_json"] if "report_json" in row.keys() else None
        self.created_at = row["created_at"]

    def to_dict(self):
        report = json.loads(self.report_json) if self.report_json else None

        return {
            "id": self.id,
            "platform": self.platform,
            "username": self.username,
            "input_data": self.input_data,
            "is_fake": self.is_fake,
            "confidence": self.confidence,
            "flagged": self.flagged,
            "blocked": self.blocked,
            "report": report,
            "created_at": self.created_at,
        }
