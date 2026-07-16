"""Rule-based "AI investigator" explainability for Instagram predictions."""

from app.ml import common_explain


def analyze_profile(data: dict) -> list:
    findings = []

    if not data.get("has_profile_picture"):
        findings.append({"message": "No profile picture set", "suspicious": True})
    else:
        findings.append({"message": "Profile picture present", "suspicious": False})

    username_length = float(data.get("username_length", 0))
    digit_count = float(data.get("username_digit_count", 0))
    digit_ratio = (digit_count / username_length) if username_length > 0 else 0
    if digit_ratio > 0.3:
        findings.append({
            "message": f"Username is mostly numbers ({int(digit_count)} of {int(username_length)} characters)",
            "suspicious": True,
        })
    else:
        findings.append({"message": "Username looks normal (not digit-heavy)", "suspicious": False})

    bio_length = float(data.get("bio_length", 0))
    if bio_length < 10:
        findings.append({"message": f"Bio is very short ({int(bio_length)} characters)", "suspicious": True})
    else:
        findings.append({"message": f"Bio length looks normal ({int(bio_length)} characters)", "suspicious": False})

    age_finding = common_explain.check_account_age(data)
    if age_finding is not None:
        findings.append(age_finding)

    return findings


def analyze_behavior(data: dict) -> list:
    findings = []

    media_count = float(data.get("media_count", 0))
    if media_count == 0:
        findings.append({"message": "No posts at all", "suspicious": True})
    else:
        findings.append({"message": f"Has posted content ({int(media_count)} posts)", "suspicious": False})

    followers = float(data.get("follower_count", 0))
    following = float(data.get("following_count", 0))
    if following > 0 and followers < 50 and following > followers * 3:
        findings.append({
            "message": f"Follows far more accounts ({int(following)}) than it's followed by ({int(followers)}) — bot-like pattern",
            "suspicious": True,
        })
    else:
        findings.append({"message": "Follower-to-following ratio looks normal", "suspicious": False})

    findings.extend(common_explain.analyze_extended_behavior(data))

    return findings


def build_report(data: dict, is_fake: bool, confidence: float, prob_fake: float = None,
                  top_features: list = None, flag_threshold: float = 0.7) -> dict:
    if prob_fake is None:
        prob_fake = confidence if is_fake else (1 - confidence)

    profile_findings = analyze_profile(data)
    behavior_findings = analyze_behavior(data)

    all_findings, suspicious_count, total_checks = common_explain.ensure_consistent_signals(
        profile_findings + behavior_findings, is_fake, top_features
    )
    # ensure_consistent_signals appends its synthetic finding to behavior for display purposes
    if len(all_findings) > len(profile_findings) + len(behavior_findings):
        behavior_findings = behavior_findings + [all_findings[-1]]

    spam = common_explain.analyze_spam(data)
    fake_news = common_explain.analyze_fake_news(data)

    risk_score, risk_level = common_explain.compute_risk_score(
        prob_fake, suspicious_count, total_checks, spam, fake_news
    )
    status = common_explain.compute_status(is_fake, confidence, flag_threshold)
    top_reasons = common_explain.build_top_reasons(all_findings, is_fake, top_features)

    return {
        "profile_analysis": profile_findings,
        "behavior_tracking": behavior_findings,
        "spam_analysis": spam,
        "fake_news_analysis": fake_news,
        "top_reasons": top_reasons,
        "suspicious_signals": suspicious_count,
        "total_signals_checked": total_checks,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "status": status,
        "verdict_summary": (
            f"{suspicious_count} of {total_checks} signals looked suspicious. "
            f"Model confidence this account is {'FAKE' if is_fake else 'REAL'}: {round(confidence * 100, 1)}%."
        ),
    }
