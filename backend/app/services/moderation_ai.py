import re
from dataclasses import dataclass
from typing import Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.moderation import ModerationLog


TOXIC_KEYWORDS = {
    "hate", "kill", "attack", "scam", "fraud", "phishing", "spam",
    "abuse", "harass", "threat", "violence", "slur", "idiot", "stupid",
}
SPAM_PATTERNS = [
    r"(https?://\S+){3,}",  # 3+ URLs in one post
    r"(.)\1{6,}",           # repeated characters like aaaaaaa
    r"\b(buy now|free money|click here|win prize|crypto giveaway)\b",
]
PII_PATTERNS = [
    r"\b\d{3}-\d{2}-\d{4}\b",  # SSN-like
    r"\b(?:\d[ -]*?){13,16}\b",  # Credit card-like
]

TOPIC_KEYWORDS = {
    "AI": ["ai", "artificial intelligence", "machine learning", "llm", "neural", "gpt", "model"],
    "Tech": ["software", "code", "developer", "api", "python", "react", "next.js", "cloud", "tech"],
    "Business": ["startup", "market", "finance", "revenue", "company", "business", "strategy"],
    "Health": ["health", "fitness", "mental", "wellness", "sleep", "nutrition", "medical"],
    "Sports": ["sports", "football", "cricket", "nba", "match", "tournament", "athlete"],
    "Design": ["ui", "ux", "design", "figma", "typography", "layout", "css"],
}


@dataclass
class ModerationResult:
    score: float
    decision: str  # approved, flagged, rejected
    reasons: list[str]


def analyze_content(text: str) -> ModerationResult:
    """
    AI-assisted content moderation scorer.
    Evaluates toxicity, spam signals, excessive caps, and PII exposure.
    Returns a normalized risk score [0.0, 1.0], decision, and human-readable reasons.
    """
    if not settings.MODERATION_ENABLED or not text.strip():
        return ModerationResult(score=0.0, decision="approved", reasons=[])

    lowered = text.lower()
    score = 0.0
    reasons: list[str] = []

    tokens = set(re.findall(r"[a-z]+", lowered))
    matched_toxic = sorted(tokens.intersection(TOXIC_KEYWORDS))
    if matched_toxic:
        score += min(0.65, 0.30 * len(matched_toxic))
        reasons.append(f"Potentially harmful or toxic language: {', '.join(matched_toxic[:4])}")

    for pattern in SPAM_PATTERNS:
        if re.search(pattern, lowered):
            score += 0.30
            reasons.append("Spam or promotional link pattern detected")
            break

    for pattern in PII_PATTERNS:
        if re.search(pattern, text):
            score += 0.35
            reasons.append("Potential sensitive PII pattern detected")
            break

    alpha_chars = [c for c in text if c.isalpha()]
    if len(alpha_chars) >= 20:
        caps_ratio = sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
        if caps_ratio > 0.75:
            score += 0.20
            reasons.append("Excessive capitalization")

    score = round(min(1.0, score), 3)
    if score >= settings.MODERATION_AUTO_REJECT_THRESHOLD:
        decision = "rejected"
    elif score >= settings.MODERATION_AUTO_FLAG_THRESHOLD:
        decision = "flagged"
    else:
        decision = "approved"

    return ModerationResult(score=score, decision=decision, reasons=reasons)


def moderate_and_log(
    db: Session,
    *,
    target_type: str,
    target_id: int,
    author_id: Optional[int],
    text: str,
) -> ModerationResult:
    """Run AI moderation on content and persist a ModerationLog entry when flagged/rejected or sampled."""
    result = analyze_content(text)
    if result.decision != "approved" or result.score > 0:
        log = ModerationLog(
            target_type=target_type,
            target_id=target_id,
            author_id=author_id,
            content_preview=text[:280],
            score=result.score,
            decision=result.decision,
            reasons=result.reasons,
        )
        db.add(log)
        db.commit()
    return result


def suggest_tags_and_summary(title: str, body: str) -> dict:
    """Generate smart AI tags, category recommendation, and a concise summary."""
    combined = f"{title} {body}".lower()
    suggested_tags: list[str] = []
    best_category = "Tech"
    best_hits = 0

    for category, keywords in TOPIC_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in combined)
        if hits > best_hits:
            best_hits = hits
            best_category = category
        for kw in keywords:
            if kw in combined and kw.title() not in suggested_tags:
                suggested_tags.append(kw.replace(" ", ""))
            if len(suggested_tags) >= 5:
                break

    if not suggested_tags:
        words = [w.strip(".,!?") for w in title.split() if len(w) > 4]
        suggested_tags = [w.lower() for w in words[:4]] or ["unify", "community"]

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body.strip()) if s.strip()]
    summary = " ".join(sentences[:2]) if sentences else body[:180]
    if len(summary) > 240:
        summary = summary[:237] + "..."

    word_count = max(1, len(body.split()))
    read_minutes = max(1, round(word_count / 200))

    return {
        "suggested_category": best_category,
        "suggested_tags": suggested_tags[:5],
        "summary": summary,
        "estimated_read_time": f"{read_minutes} min read",
    }
