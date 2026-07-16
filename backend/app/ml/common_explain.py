"""
Shared "AI investigator" logic used by both the Instagram and Twitter
explainability modules:

  - Extended behavior signals (posting frequency, link sharing, duplicates, spam keywords)
  - Spam Analysis section
  - Fake News Indicators section
  - Final combined Risk Score / Risk Level
  - Auto-flag Status
  - Top Reasons Behind Prediction (rule-based, with an ML feature-importance fallback)

All new inputs are OPTIONAL. If a field isn't present in the submitted data,
the corresponding check is simply skipped, so older payloads (without these
fields) keep working exactly as before.
"""


def check_account_age(data: dict, new_account_threshold_days: float = 30):
    """Returns a single profile-analysis finding for account age, or None if
    account_age_days wasn't submitted (keeps old payloads working)."""
    age = data.get("account_age_days")
    if age is None or age == "":
        return None

    age = float(age)
    if age < new_account_threshold_days:
        return {
            "message": f"Newly created account ({int(age)} day{'s' if age != 1 else ''} old)",
            "suspicious": True,
        }
    return {
        "message": f"Account age looks genuine ({int(age)} days old)",
        "suspicious": False,
    }


def analyze_extended_behavior(data: dict) -> list:
    """Optional deeper behavior-investigation signals."""
    findings = []

    posts_per_day = data.get("posts_per_day")
    if posts_per_day not in (None, ""):
        posts_per_day = float(posts_per_day)
        if posts_per_day >= 20:
            findings.append({
                "message": f"Extremely high posting frequency ({posts_per_day:g} posts/day)",
                "suspicious": True,
            })
        else:
            findings.append({"message": "Posting frequency looks normal", "suspicious": False})

    avg_gap = data.get("avg_time_between_posts_minutes")
    if avg_gap not in (None, ""):
        avg_gap = float(avg_gap)
        if avg_gap < 5:
            findings.append({
                "message": f"Posts almost back-to-back (avg {avg_gap:g} min apart) — automation-like",
                "suspicious": True,
            })
        else:
            findings.append({"message": "Time between posts looks human-like", "suspicious": False})

    ext_link_pct = data.get("external_link_pct")
    if ext_link_pct not in (None, ""):
        ext_link_pct = float(ext_link_pct)
        if ext_link_pct >= 50:
            findings.append({
                "message": f"Excessive external links shared ({ext_link_pct:g}% of posts)",
                "suspicious": True,
            })
        else:
            findings.append({"message": "Link sharing normal", "suspicious": False})

    dup_pct = data.get("duplicate_post_pct")
    if dup_pct not in (None, ""):
        dup_pct = float(dup_pct)
        if dup_pct >= 30:
            findings.append({
                "message": f"High duplicate/repeated post ratio ({dup_pct:g}%)",
                "suspicious": True,
            })
        else:
            findings.append({"message": "Duplicate posts not detected", "suspicious": False})

    spam_kw = data.get("spam_keyword_count")
    if spam_kw not in (None, ""):
        spam_kw = float(spam_kw)
        if spam_kw >= 3:
            findings.append({
                "message": f"Spam keywords detected ({int(spam_kw)} found)",
                "suspicious": True,
            })
        else:
            findings.append({"message": "No spam keywords detected", "suspicious": False})

    return findings


def analyze_spam(data: dict) -> dict:
    """Simple, explainable spam scoring out of 4."""
    spam_links_count = float(data.get("spam_links_count", 0) or 0)
    spam_keyword_count = float(data.get("spam_keyword_count", 0) or 0)
    duplicate_post_pct = float(data.get("duplicate_post_pct", 0) or 0)
    repeated_hashtags = bool(data.get("repeated_hashtags", False))

    score = 0

    if spam_links_count >= 3:
        spam_links_label = "High"
        score += 1
    elif spam_links_count >= 1:
        spam_links_label = "Low"
        score += 1
    else:
        spam_links_label = "None"

    if spam_keyword_count >= 5:
        keyword_label = "High"
        score += 1
    elif spam_keyword_count >= 1:
        keyword_label = "Low"
        score += 1
    else:
        keyword_label = "None"

    repeated_messages_detected = duplicate_post_pct >= 30
    if repeated_messages_detected:
        score += 1

    if repeated_hashtags:
        score += 1

    return {
        "spam_links": spam_links_label,
        "spam_keywords": keyword_label,
        "repeated_messages": "Detected" if repeated_messages_detected else "Not Detected",
        "repeated_hashtags": "Detected" if repeated_hashtags else "Not Detected",
        "score": score,
        "max_score": 4,
    }


def analyze_fake_news(data: dict) -> dict:
    """Simple, explainable fake-news risk (Low / Medium / High)."""
    suspicious_urls = bool(data.get("suspicious_urls", False)) or float(data.get("external_link_pct", 0) or 0) >= 60
    sensational_keywords = bool(data.get("sensational_keywords", False)) or float(data.get("spam_keyword_count", 0) or 0) >= 3
    mass_reposting = bool(data.get("mass_reposting", False)) or float(data.get("duplicate_post_pct", 0) or 0) >= 50
    copy_pasted_content = bool(data.get("copy_pasted_content", False)) or float(data.get("duplicate_post_pct", 0) or 0) >= 70

    indicator_count = sum([suspicious_urls, sensational_keywords, mass_reposting, copy_pasted_content])

    if indicator_count >= 3:
        risk = "High"
    elif indicator_count >= 1:
        risk = "Medium"
    else:
        risk = "Low"

    return {
        "suspicious_urls": suspicious_urls,
        "repeated_sensational_keywords": sensational_keywords,
        "mass_reposting": mass_reposting,
        "copy_pasted_content": copy_pasted_content,
        "risk": risk,
    }


_FAKE_NEWS_RISK_WEIGHT = {"Low": 0.15, "Medium": 0.5, "High": 0.9}


def compute_risk_score(prob_fake: float, suspicious_count: int, total_checks: int,
                        spam: dict, fake_news: dict) -> tuple:
    """
    Combines ML confidence with rule-based signals into one 0-100 Final Risk Score.
      55% - ML model's probability the account is fake
      20% - proportion of profile/behavior signals that were suspicious
      15% - spam score
      10% - fake news risk
    """
    rule_ratio = (suspicious_count / total_checks) if total_checks else 0
    spam_ratio = (spam["score"] / spam["max_score"]) if spam.get("max_score") else 0
    fake_news_ratio = _FAKE_NEWS_RISK_WEIGHT.get(fake_news.get("risk"), 0)

    score = (prob_fake * 55) + (rule_ratio * 20) + (spam_ratio * 15) + (fake_news_ratio * 10)
    score = max(0, min(100, round(score)))

    if score >= 70:
        level = "High"
    elif score >= 40:
        level = "Medium"
    else:
        level = "Low"

    return score, level


def compute_status(is_fake: bool, confidence: float, threshold: float = 0.7) -> str:
    """Requirement 7 - Auto Flagging: Fake AND confidence >= threshold => FLAGGED."""
    return "FLAGGED" if (is_fake and confidence >= threshold) else "Not Flagged"


def build_top_reasons(rule_findings: list, is_fake: bool, top_features: list = None, max_reasons: int = 5) -> list:
    """
    Requirement 6 - Explainable AI. Prefers concrete rule-based reasons (already
    human-readable). If the model predicted Fake but literally none of the rule
    checks tripped (requirement 10's "0/5 signals but Prediction Fake" bug),
    falls back to the ML model's own feature importances so there's always a
    real explanation on screen.
    """
    reasons = [f["message"] for f in rule_findings if f["suspicious"]]
    reasons = reasons[:max_reasons]

    if not reasons and is_fake:
        if top_features:
            names = ", ".join(feat["name"].replace("_", " ") for feat in top_features[:3])
            reasons.append(
                f"No single obvious red flag, but the ML model's most influential "
                f"features for this account were: {names}"
            )
        else:
            reasons.append(
                "The overall combination of profile and behavior features matches "
                "patterns the model statistically associates with fake accounts"
            )

    return reasons


def ensure_consistent_signals(rule_findings: list, is_fake: bool, top_features: list = None) -> tuple:
    """
    Requirement 10 fix: if the model says FAKE but every single rule-based
    check came back clean (0 suspicious signals), that's misleading. Inject
    one explicit synthetic finding so the investigation report is never
    "0/N suspicious signals, Prediction: FAKE".
    Returns (findings, suspicious_count, total_checks).
    """
    suspicious_count = sum(1 for f in rule_findings if f["suspicious"])
    total_checks = len(rule_findings)

    if is_fake and suspicious_count == 0:
        if top_features:
            names = ", ".join(feat["name"].replace("_", " ") for feat in top_features[:2])
            message = f"No obvious rule violations, but ML model weighted {names} heavily toward FAKE"
        else:
            message = "No obvious rule violations, but the ML model's learned pattern still points to FAKE"
        rule_findings = rule_findings + [{"message": message, "suspicious": True}]
        suspicious_count = 1
        total_checks += 1

    return rule_findings, suspicious_count, total_checks
