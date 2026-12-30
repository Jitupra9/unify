from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user, rate_limit
from app.core.database import get_db
from app.core.redis import redis_client
from app.models import Follow, Opinion, Reaction, SavedItem, User
from app.schemas.content import OpinionCreate, ReactionRequest
from app.services.moderation_ai import moderate_and_log

router = APIRouter(prefix="/opinions", tags=["Opinions"])


def _serialize_opinion(db: Session, op: Opinion, viewer_id: Optional[int] = None) -> dict:
    author = db.get(User, op.author_id)
    followers_count = 0
    if author:
        followers_count = len(db.scalars(select(Follow.id).where(Follow.following_id == author.id)).all())

    user_reaction = None
    is_saved = False
    if viewer_id:
        rx = db.scalar(
            select(Reaction).where(
                Reaction.user_id == viewer_id,
                Reaction.target_type == "opinion",
                Reaction.target_id == op.id,
            )
        )
        user_reaction = rx.reaction_type if rx else None
        is_saved = (
            db.scalar(
                select(SavedItem.id).where(
                    SavedItem.user_id == viewer_id,
                    SavedItem.target_type == "opinion",
                    SavedItem.target_id == op.id,
                )
            )
            is not None
        )

    return {
        "id": str(op.id),
        "numeric_id": op.id,
        "author": {
            "id": str(author.id) if author else "0",
            "name": f"{author.first_name} {author.last_name}".strip() if author else "User",
            "avatar": (author.avatar_url or f"{author.first_name[:1]}{author.last_name[:1]}".upper()) if author else "U",
            "badge": author.job_role if author else "Member",
            "followers": followers_count,
        },
        "content": {
            "title": op.title,
            "body": op.body,
            "media": op.media or [],
            "links": op.links or [],
        },
        "stats": {
            "likes": op.likes_count,
            "dislikes": op.dislikes_count,
            "comments": op.comments_count,
            "shares": op.shares_count,
            "saves": op.saves_count,
            "views": op.views_count,
        },
        "tags": op.tags or [],
        "category": op.category,
        "timestamp": op.created_at.strftime("%b %d, %Y %H:%M"),
        "trending": op.is_trending,
        "isEdited": op.is_edited,
        "isSponsored": op.is_sponsored,
        "user_reaction": user_reaction,
        "is_saved": is_saved,
        "moderation_status": op.moderation_status,
    }


@router.get("")
def list_opinions(
    tab: str = Query("trending"),  # trending, recent, following
    category: Optional[str] = None,
    search: Optional[str] = None,
    author_id: Optional[int] = None,
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = select(Opinion).where(Opinion.moderation_status != "rejected")
    if category and category.lower() != "all":
        query = query.where(Opinion.category.ilike(category))
    if author_id:
        query = query.where(Opinion.author_id == author_id)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(Opinion.title.ilike(pattern), Opinion.body.ilike(pattern)))
    if tab == "following" and viewer:
        following_ids = db.scalars(select(Follow.following_id).where(Follow.follower_id == viewer.id)).all()
        if following_ids:
            query = query.where(Opinion.author_id.in_(following_ids))
        else:
            return []

    if tab == "trending":
        query = query.order_by(desc(Opinion.is_trending), desc(Opinion.likes_count), desc(Opinion.created_at))
    else:
        query = query.order_by(desc(Opinion.created_at))

    items = db.scalars(query.offset(offset).limit(limit)).all()
    return [_serialize_opinion(db, op, viewer.id if viewer else None) for op in items]


@router.get("/trending-tags")
def get_trending_tags(db: Session = Depends(get_db)):
    opinions = db.scalars(select(Opinion).where(Opinion.moderation_status != "rejected")).all()
    counts: dict[str, int] = {}
    for op in opinions:
        for tag in op.tags or []:
            counts[tag] = counts.get(tag, 0) + 1
    sorted_tags = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]
    return [{"name": k, "posts": v} for k, v in sorted_tags]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("create_opinion", limit=20, window_seconds=60))])
def create_opinion(
    payload: OpinionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    op = Opinion(
        author_id=current_user.id,
        title=payload.title,
        body=payload.body,
        category=payload.category,
        tags=payload.tags,
        media=payload.media,
        links=payload.links,
    )
    db.add(op)
    db.flush()

    mod = moderate_and_log(
        db,
        target_type="opinion",
        target_id=op.id,
        author_id=current_user.id,
        text=f"{payload.title}\n{payload.body}",
    )
    op.moderation_status = mod.decision
    op.moderation_score = mod.score
    op.moderation_reason = "; ".join(mod.reasons) if mod.reasons else None
    db.commit()
    db.refresh(op)
    redis_client.invalidate_prefix("search:")
    return _serialize_opinion(db, op, current_user.id)


@router.post("/{opinion_id}/react")
def react_to_opinion(
    opinion_id: int,
    payload: ReactionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    op = db.get(Opinion, opinion_id)
    if not op:
        raise HTTPException(status_code=404, detail="Opinion not found")
    if payload.reaction_type not in {"like", "dislike"}:
        raise HTTPException(status_code=400, detail="Reaction must be like or dislike")

    existing = db.scalar(
        select(Reaction).where(
            Reaction.user_id == current_user.id,
            Reaction.target_type == "opinion",
            Reaction.target_id == opinion_id,
        )
    )
    if existing and existing.reaction_type == payload.reaction_type:
        db.delete(existing)
        if payload.reaction_type == "like":
            op.likes_count = max(0, op.likes_count - 1)
        else:
            op.dislikes_count = max(0, op.dislikes_count - 1)
        user_reaction = None
    else:
        if existing:
            if existing.reaction_type == "like":
                op.likes_count = max(0, op.likes_count - 1)
            else:
                op.dislikes_count = max(0, op.dislikes_count - 1)
            existing.reaction_type = payload.reaction_type
        else:
            db.add(
                Reaction(
                    user_id=current_user.id,
                    target_type="opinion",
                    target_id=opinion_id,
                    reaction_type=payload.reaction_type,
                )
            )
        if payload.reaction_type == "like":
            op.likes_count += 1
        else:
            op.dislikes_count += 1
        user_reaction = payload.reaction_type

    db.commit()
    return {
        "likes": op.likes_count,
        "dislikes": op.dislikes_count,
        "user_reaction": user_reaction,
    }


@router.post("/{opinion_id}/share")
def share_opinion(opinion_id: int, db: Session = Depends(get_db)):
    op = db.get(Opinion, opinion_id)
    if not op:
        raise HTTPException(status_code=404, detail="Opinion not found")
    op.shares_count += 1
    db.commit()
    return {"shares": op.shares_count}
