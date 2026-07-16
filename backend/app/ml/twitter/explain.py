
from app.ml import common_explain


def analyze_profile(data: dict) -> list:
    findings = []

    bio_length = float(data.get("bio_length", 0))
    if bio_length < 25:
        findings.append({"message": f"Bio is short or empty ({int(bio_length)} characters)", "suspicious": True})
    else:
        findings.append({"message": f"Bio length looks normal ({int(bio_length)} characters)", "suspicious": False})

    listed_count = float(data.get("listed_count", 0))
    if listed_count == 0:
        findings.append({"message": "Not included in any public lists (real accounts often are)", "suspicious": True})
    else:
        findings.append({"message": f"Appears in {int(listed_count)} public list(s) — a credibility signal", "suspicious": False})

    age_finding = common_explain.check_account_age(data)
    if age_finding is not None:
        findings.append(age_finding)

    return findings


def analyze_behavior(data: dict) -> list:
    findings = []

    account_age_days = max(float(data.get("account_age_days", 1)), 1)
    statuses_count = float(data.get("statuses_count", 0))
    posts_per_day = statuses_count / account_age_days

    if posts_per_day < 0.1:
        findings.append({
            "message": f"Barely ever posts ({round(posts_per_day, 3)} tweets/day) — typical of inactive purchased-follower accounts",
            "suspicious": True,
        })
    else:
        findings.append({"message": f"Posting activity looks normal ({round(posts_per_day, 2)} tweets/day)", "suspicious": False})

    followers = float(data.get("follower_count", 0))
    if followers < 30:
        findings.append({"message": f"Very few followers ({int(followers)})", "suspicious": True})
    else:
        findings.append({"message": f"Follower count looks normal ({int(followers)})", "suspicious": False})

    following = float(data.get("following_count", 0))
    if following > 0 and followers > 0 and following > followers * 3:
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
