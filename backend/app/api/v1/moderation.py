from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models import Article, Comment, ModerationLog, Opinion, Post, User
from app.schemas.content import AISuggestRequest
from app.schemas.messaging import ModerationDecisionRequest
from app.services.moderation_ai import analyze_content, suggest_tags_and_summary

router = APIRouter(prefix="/moderation", tags=["AI & Moderation"])


@router.post("/ai/suggest")
def ai_suggest_metadata(payload: AISuggestRequest):
    """AI helper: suggest tags, category, summary, and read time for drafts."""
    return suggest_tags_and_summary(payload.title, payload.body)


@router.post("/ai/check")
def ai_check_text(payload: AISuggestRequest):
    """Run live AI moderation check on draft text before publishing."""
    res = analyze_content(f"{payload.title}\n{payload.body}")
    return {"score": res.score, "decision": res.decision, "reasons": res.reasons}


@router.get("/queue", dependencies=[Depends(require_roles("admin", "moderator"))])
def list_moderation_queue(
    decision: Optional[str] = Query(None),  # flagged, rejected, approved
    db: Session = Depends(get_db),
):
    query = select(ModerationLog).order_by(desc(ModerationLog.created_at))
    if decision:
        query = query.where(ModerationLog.decision == decision)
    logs = db.scalars(query.limit(50)).all()
    return [
        {
            "id": log.id,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "author_id": log.author_id,
            "content_preview": log.content_preview,
            "score": log.score,
            "decision": log.decision,
            "reasons": log.reasons or [],
            "review_note": log.review_note,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.post("/queue/{log_id}/decide", dependencies=[Depends(require_roles("admin", "moderator"))])
def decide_moderation_item(
    log_id: int,
    payload: ModerationDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.decision not in {"approved", "flagged", "rejected"}:
        raise HTTPException(status_code=400, detail="Decision must be approved, flagged, or rejected")

    log = db.get(ModerationLog, log_id)
    if not log:
        raise HTTPException(status_code=404, detail="Moderation log not found")

    log.decision = payload.decision
    log.reviewed_by_id = current_user.id
    log.review_note = payload.review_note

    model_map = {
        "post": Post,
        "article": Article,
        "opinion": Opinion,
        "comment": Comment,
    }
    model_cls = model_map.get(log.target_type)
    if model_cls:
        target = db.get(model_cls, log.target_id)
        if target:
            target.moderation_status = payload.decision

    db.commit()
    return {"success": True, "id": log.id, "decision": log.decision}
