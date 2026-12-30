from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, rate_limit
from app.core.database import get_db
from app.models import Article, Comment, Notification, Opinion, Post, User
from app.schemas.content import CommentCreate
from app.services.moderation_ai import moderate_and_log

router = APIRouter(prefix="/comments", tags=["Comments"])


def _serialize_comment(db: Session, c: Comment, replies: list[Comment]) -> dict:
    author = db.get(User, c.author_id)
    return {
        "id": c.id,
        "userId": str(c.author_id),
        "userName": f"{author.first_name} {author.last_name}".strip() if author else "User",
        "userAvatar": (author.avatar_url or f"{author.first_name[:1]}{author.last_name[:1]}".upper()) if author else "U",
        "content": c.content,
        "timestamp": c.created_at.strftime("%b %d, %H:%M"),
        "likes": c.likes_count,
        "moderation_status": c.moderation_status,
        "replies": [_serialize_comment(db, r, []) for r in replies],
    }


@router.get("")
def list_comments(
    target_type: str = Query(...),
    target_id: int = Query(...),
    db: Session = Depends(get_db),
):
    top_level = db.scalars(
        select(Comment)
        .where(
            Comment.target_type == target_type,
            Comment.target_id == target_id,
            Comment.parent_id.is_(None),
            Comment.moderation_status != "rejected",
        )
        .order_by(desc(Comment.created_at))
    ).all()

    results = []
    for c in top_level:
        replies = db.scalars(
            select(Comment)
            .where(Comment.parent_id == c.id, Comment.moderation_status != "rejected")
            .order_by(Comment.created_at.asc())
        ).all()
        results.append(_serialize_comment(db, c, list(replies)))
    return results


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("create_comment", limit=40, window_seconds=60))])
def create_comment(
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_author_id = None
    if payload.target_type == "post":
        target = db.get(Post, payload.target_id)
        if not target:
            raise HTTPException(status_code=404, detail="Post not found")
        target.comments_count += 1
        target_author_id = target.author_id
    elif payload.target_type == "article":
        target = db.get(Article, payload.target_id)
        if not target:
            raise HTTPException(status_code=404, detail="Article not found")
        target.comments_count += 1
        target_author_id = target.author_id
    elif payload.target_type == "opinion":
        target = db.get(Opinion, payload.target_id)
        if not target:
            raise HTTPException(status_code=404, detail="Opinion not found")
        target.comments_count += 1
        target_author_id = target.author_id
    else:
        raise HTTPException(status_code=400, detail="Unsupported target_type")

    comment = Comment(
        author_id=current_user.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        parent_id=payload.parent_id,
        content=payload.content,
    )
    db.add(comment)
    db.flush()

    mod = moderate_and_log(
        db,
        target_type="comment",
        target_id=comment.id,
        author_id=current_user.id,
        text=payload.content,
    )
    comment.moderation_status = mod.decision
    comment.moderation_score = mod.score

    if target_author_id and target_author_id != current_user.id:
        db.add(
            Notification(
                user_id=target_author_id,
                actor_id=current_user.id,
                type="comment",
                title="New Comment",
                content=f"{current_user.first_name} {current_user.last_name} commented on your {payload.target_type}",
                target_type=payload.target_type,
                target_id=payload.target_id,
            )
        )

    db.commit()
    db.refresh(comment)
    return _serialize_comment(db, comment, [])
