from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user, rate_limit
from app.core.database import get_db
from app.core.redis import redis_client
from app.models import Comment, Notification, Post, Reaction, SavedItem, Story, User
from app.schemas.content import PostCreate, ReactionRequest
from app.services.moderation_ai import moderate_and_log

router = APIRouter(prefix="/posts", tags=["Posts & Feed"])


def _serialize_post(db: Session, post: Post, viewer_id: Optional[int] = None) -> dict:
    author = db.get(User, post.author_id)
    is_liked = False
    is_saved = False
    if viewer_id:
        is_liked = (
            db.scalar(
                select(Reaction.id).where(
                    Reaction.user_id == viewer_id,
                    Reaction.target_type == "post",
                    Reaction.target_id == post.id,
                )
            )
            is not None
        )
        is_saved = (
            db.scalar(
                select(SavedItem.id).where(
                    SavedItem.user_id == viewer_id,
                    SavedItem.target_type.in_(["post", "video"]),
                    SavedItem.target_id == post.id,
                )
            )
            is not None
        )

    comments = db.scalars(
        select(Comment)
        .where(Comment.target_type == "post", Comment.target_id == post.id, Comment.moderation_status != "rejected")
        .order_by(desc(Comment.created_at))
        .limit(5)
    ).all()
    comments_list = []
    for c in comments:
        cu = db.get(User, c.author_id)
        comments_list.append({
            "id": c.id,
            "user": f"{cu.first_name} {cu.last_name}".strip() if cu else "User",
            "text": c.content,
            "time": c.created_at.strftime("%b %d, %H:%M"),
        })

    return {
        "id": post.id,
        "author_id": post.author_id,
        "user": f"{author.first_name} {author.last_name}".strip() if author else "User",
        "handle": f"@{author.username}" if author else "@user",
        "avatar": (author.avatar_url or f"{author.first_name[:1]}{author.last_name[:1]}".upper()) if author else "U",
        "time": post.created_at.strftime("%b %d, %H:%M"),
        "content": post.content,
        "media_url": post.media_url,
        "media_type": post.media_type,
        "thumbnail_url": post.thumbnail_url,
        "hasImage": post.media_type == "image",
        "hasVideo": post.media_type in ("video", "reel"),
        "category": post.category,
        "tags": post.tags or [],
        "likes": post.likes_count,
        "comments": post.comments_count,
        "shares": post.shares_count,
        "views": post.views_count,
        "isLiked": is_liked,
        "isSaved": is_saved,
        "moderation_status": post.moderation_status,
        "commentsList": comments_list,
    }


@router.get("")
def list_posts(
    tab: str = Query("posts"),  # posts, videos, photos, reels
    author_id: Optional[int] = None,
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    cache_key = f"feed:posts:{tab}:{author_id}:{limit}:{offset}:{viewer.id if viewer else 0}"
    cached = redis_client.get_json(cache_key)
    if cached is not None:
        return cached

    query = select(Post).where(Post.moderation_status != "rejected")
    if tab == "videos":
        query = query.where(Post.media_type.in_(["video", "reel"]))
    elif tab == "photos":
        query = query.where(Post.media_type == "image")
    elif tab == "reels":
        query = query.where(Post.media_type == "reel")
    if author_id:
        query = query.where(Post.author_id == author_id)

    posts = db.scalars(query.order_by(desc(Post.created_at)).offset(offset).limit(limit)).all()
    result = [_serialize_post(db, p, viewer.id if viewer else None) for p in posts]
    redis_client.set_json(cache_key, result, ttl_seconds=30)
    return result


@router.get("/stories")
def list_stories(db: Session = Depends(get_db)):
    stories = db.scalars(select(Story).order_by(desc(Story.created_at)).limit(15)).all()
    res = []
    for s in stories:
        u = db.get(User, s.author_id)
        res.append({
            "id": s.id,
            "user": f"{u.first_name} {u.last_name}".strip() if u else "User",
            "avatar": (u.avatar_url or f"{u.first_name[:1]}{u.last_name[:1]}".upper()) if u else "U",
            "caption": s.caption,
            "media_url": s.media_url,
            "hasStory": True,
            "isNew": True,
            "color": s.color,
        })
    return res


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("create_post", limit=30, window_seconds=60))])
def create_post(
    payload: PostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = Post(
        author_id=current_user.id,
        content=payload.content,
        media_url=payload.media_url,
        media_type=payload.media_type,
        thumbnail_url=payload.thumbnail_url,
        category=payload.category,
        tags=payload.tags,
    )
    db.add(post)
    db.flush()

    mod = moderate_and_log(
        db,
        target_type="post",
        target_id=post.id,
        author_id=current_user.id,
        text=payload.content,
    )
    post.moderation_status = mod.decision
    post.moderation_score = mod.score
    post.moderation_reason = "; ".join(mod.reasons) if mod.reasons else None
    db.commit()
    db.refresh(post)

    redis_client.invalidate_prefix("feed:posts:")
    return _serialize_post(db, post, current_user.id)


@router.post("/{post_id}/react")
def react_to_post(
    post_id: int,
    payload: ReactionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = db.scalar(
        select(Reaction).where(
            Reaction.user_id == current_user.id,
            Reaction.target_type == "post",
            Reaction.target_id == post_id,
        )
    )
    if existing:
        db.delete(existing)
        post.likes_count = max(0, post.likes_count - 1)
        is_liked = False
    else:
        db.add(
            Reaction(
                user_id=current_user.id,
                target_type="post",
                target_id=post_id,
                reaction_type=payload.reaction_type,
            )
        )
        post.likes_count += 1
        is_liked = True
        if post.author_id != current_user.id:
            db.add(
                Notification(
                    user_id=post.author_id,
                    actor_id=current_user.id,
                    type="like",
                    title="Post Liked",
                    content=f"{current_user.first_name} {current_user.last_name} liked your post",
                    target_type="post",
                    target_id=post.id,
                )
            )
    db.commit()
    redis_client.invalidate_prefix("feed:posts:")
    return {"likes": post.likes_count, "isLiked": is_liked}


@router.post("/{post_id}/share")
def share_post(post_id: int, db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    post.shares_count += 1
    db.commit()
    redis_client.invalidate_prefix("feed:posts:")
    return {"shares": post.shares_count}
