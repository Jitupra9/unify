from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.core.database import get_db
from app.models import Article, Comment, Follow, FriendRequest, Notification, Opinion, Post, User
from app.schemas.user import PersonalInfoUpdate, SkillsUpdate, SocialLinksUpdate

router = APIRouter(prefix="/users", tags=["Users & Profiles"])


def _serialize_user_profile(db: Session, user: User, viewer_id: Optional[int] = None) -> dict:
    followers_count = db.scalar(select(func.count(Follow.id)).where(Follow.following_id == user.id)) or 0
    following_count = db.scalar(select(func.count(Follow.id)).where(Follow.follower_id == user.id)) or 0
    posts_count = db.scalar(select(func.count(Post.id)).where(Post.author_id == user.id)) or 0
    articles_count = db.scalar(select(func.count(Article.id)).where(Article.author_id == user.id)) or 0
    opinions_count = db.scalar(select(func.count(Opinion.id)).where(Opinion.author_id == user.id)) or 0

    is_following = False
    if viewer_id and viewer_id != user.id:
        is_following = (
            db.scalar(
                select(Follow.id).where(Follow.follower_id == viewer_id, Follow.following_id == user.id)
            )
            is not None
        )

    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": f"{user.first_name} {user.last_name}".strip(),
        "role": user.role,
        "is_premium": user.is_premium,
        "is_online": user.is_online,
        "avatar_url": user.avatar_url,
        "bio": user.bio,
        "gender": user.gender,
        "phone": user.phone,
        "secondary_email": user.secondary_email,
        "company": user.company,
        "location": user.location,
        "job_role": user.job_role,
        "website": user.website,
        "available_hours": user.available_hours,
        "status_text": user.status_text,
        "skills": user.skills or [],
        "social_links": user.social_links or [],
        "followers_count": followers_count,
        "following_count": following_count,
        "posts_count": posts_count + articles_count + opinions_count,
        "is_following": is_following,
        "created_at": user.created_at.isoformat(),
    }


@router.get("/me/profile")
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_user_profile(db, current_user, current_user.id)


@router.put("/me/personal-info")
def update_personal_info(
    payload: PersonalInfoUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return _serialize_user_profile(db, current_user, current_user.id)


@router.put("/me/skills")
def update_skills(
    payload: SkillsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cleaned = [s.strip() for s in payload.skills if s.strip()]
    current_user.skills = list(dict.fromkeys(cleaned))
    db.commit()
    db.refresh(current_user)
    return {"skills": current_user.skills}


@router.put("/me/social-links")
def update_social_links(
    payload: SocialLinksUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.social_links = payload.social_links
    db.commit()
    db.refresh(current_user)
    return {"social_links": current_user.social_links}


@router.get("/me/stats")
def get_my_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_user_stats(db, current_user.id)


@router.get("/{user_id}/stats")
def get_user_stats(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _get_user_stats(db, user_id)


def _get_user_stats(db: Session, user_id: int) -> dict:
    articles = db.scalar(select(func.count(Article.id)).where(Article.author_id == user_id)) or 0
    posts = db.scalar(select(func.count(Post.id)).where(Post.author_id == user_id, Post.media_type.in_(["text", "image"]))) or 0
    videos = db.scalar(select(func.count(Post.id)).where(Post.author_id == user_id, Post.media_type.in_(["video", "reel"]))) or 0
    opinions = db.scalar(select(func.count(Opinion.id)).where(Opinion.author_id == user_id)) or 0
    followers = db.scalar(select(func.count(Follow.id)).where(Follow.following_id == user_id)) or 0
    following = db.scalar(select(func.count(Follow.id)).where(Follow.follower_id == user_id)) or 0

    post_views = db.scalar(select(func.coalesce(func.sum(Post.views_count), 0)).where(Post.author_id == user_id)) or 0
    article_views = db.scalar(select(func.coalesce(func.sum(Article.views_count), 0)).where(Article.author_id == user_id)) or 0
    opinion_views = db.scalar(select(func.coalesce(func.sum(Opinion.views_count), 0)).where(Opinion.author_id == user_id)) or 0

    post_likes = db.scalar(select(func.coalesce(func.sum(Post.likes_count), 0)).where(Post.author_id == user_id)) or 0
    article_likes = db.scalar(select(func.coalesce(func.sum(Article.likes_count), 0)).where(Article.author_id == user_id)) or 0
    opinion_likes = db.scalar(select(func.coalesce(func.sum(Opinion.likes_count), 0)).where(Opinion.author_id == user_id)) or 0

    comments = db.scalar(select(func.count(Comment.id)).where(Comment.author_id == user_id)) or 0
    likes = post_likes + article_likes + opinion_likes
    views = post_views + article_views + opinion_views

    return {
        "articles": articles,
        "followers": followers,
        "following": following,
        "views": views,
        "posts": posts,
        "videos": videos,
        "opinions": opinions,
        "likes": likes,
        "comments": comments,
        "engagements": likes + comments,
    }


@router.get("/suggestions")
def get_suggested_people(
    limit: int = 8,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = select(User).where(User.is_active == True)
    if viewer:
        query = query.where(User.id != viewer.id)
    users = db.scalars(query.limit(limit)).all()

    following_ids: set[int] = set()
    if viewer:
        following_ids = set(
            db.scalars(select(Follow.following_id).where(Follow.follower_id == viewer.id)).all()
        )

    return [
        {
            "id": u.id,
            "name": f"{u.first_name} {u.last_name}".strip() or u.username,
            "username": u.username,
            "role": u.job_role,
            "bio": u.bio,
            "avatar": u.avatar_url or f"{u.first_name[:1]}{u.last_name[:1]}".upper() or "U",
            "online": u.is_online,
            "is_following": u.id in following_ids,
            "followers": db.scalar(select(func.count(Follow.id)).where(Follow.following_id == u.id)) or 0,
        }
        for u in users
    ]


@router.get("/friend-requests")
def list_friend_requests(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reqs = db.scalars(
        select(FriendRequest).where(
            FriendRequest.receiver_id == current_user.id,
            FriendRequest.status == "pending",
        )
    ).all()
    results = []
    for req in reqs:
        sender = db.get(User, req.sender_id)
        if not sender:
            continue
        results.append({
            "id": req.id,
            "sender_id": sender.id,
            "name": f"{sender.first_name} {sender.last_name}".strip() or sender.username,
            "avatar": sender.avatar_url or f"{sender.first_name[:1]}{sender.last_name[:1]}".upper(),
            "mutual": 3,
        })
    return results


@router.post("/friend-requests/{request_id}/{action}")
def respond_friend_request(
    request_id: int,
    action: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if action not in {"accept", "reject"}:
        raise HTTPException(status_code=400, detail="Action must be accept or reject")
    req = db.get(FriendRequest, request_id)
    if not req or req.receiver_id != current_user.id:
        raise HTTPException(status_code=404, detail="Friend request not found")

    req.status = "accepted" if action == "accept" else "rejected"
    if action == "accept":
        existing_follow = db.scalar(
            select(Follow).where(Follow.follower_id == current_user.id, Follow.following_id == req.sender_id)
        )
        if not existing_follow:
            db.add(Follow(follower_id=current_user.id, following_id=req.sender_id))
        reverse_follow = db.scalar(
            select(Follow).where(Follow.follower_id == req.sender_id, Follow.following_id == current_user.id)
        )
        if not reverse_follow:
            db.add(Follow(follower_id=req.sender_id, following_id=current_user.id))
        db.add(
            Notification(
                user_id=req.sender_id,
                actor_id=current_user.id,
                type="request_accepted",
                title="Friend Request Accepted",
                content=f"{current_user.first_name} {current_user.last_name} accepted your friend request",
                target_type="user",
                target_id=current_user.id,
            )
        )
    db.commit()
    return {"success": True, "status": req.status}


@router.get("/{user_id}")
def get_user_profile(
    user_id: int,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _serialize_user_profile(db, user, viewer.id if viewer else None)


@router.post("/{user_id}/follow")
def toggle_follow(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    existing = db.scalar(
        select(Follow).where(Follow.follower_id == current_user.id, Follow.following_id == user_id)
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"is_following": False}

    db.add(Follow(follower_id=current_user.id, following_id=user_id))
    db.add(
        Notification(
            user_id=user_id,
            actor_id=current_user.id,
            type="follow",
            title="New Follower",
            content=f"{current_user.first_name} {current_user.last_name} started following you",
            target_type="user",
            target_id=current_user.id,
        )
    )
    db.commit()
    return {"is_following": True}


@router.get("/{user_id}/followers")
def get_followers(
    user_id: int,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Follow).where(Follow.following_id == user_id)).all()
    viewer_following = set()
    if viewer:
        viewer_following = set(
            db.scalars(select(Follow.following_id).where(Follow.follower_id == viewer.id)).all()
        )
    result = []
    for row in rows:
        u = db.get(User, row.follower_id)
        if not u:
            continue
        result.append({
            "id": u.id,
            "name": f"{u.first_name} {u.last_name}".strip() or u.username,
            "avatar": u.avatar_url or f"{u.first_name[:1]}{u.last_name[:1]}".upper(),
            "role": u.job_role,
            "isFollowing": u.id in viewer_following,
            "followsYou": True,
            "isCloseFriend": row.is_close_friend,
        })
    return result


@router.get("/{user_id}/following")
def get_following(
    user_id: int,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Follow).where(Follow.follower_id == user_id)).all()
    follower_ids = set(
        db.scalars(select(Follow.follower_id).where(Follow.following_id == user_id)).all()
    )
    result = []
    for row in rows:
        u = db.get(User, row.following_id)
        if not u:
            continue
        result.append({
            "id": u.id,
            "name": f"{u.first_name} {u.last_name}".strip() or u.username,
            "avatar": u.avatar_url or f"{u.first_name[:1]}{u.last_name[:1]}".upper(),
            "role": u.job_role,
            "isFollowing": True,
            "followsYou": u.id in follower_ids,
            "isCloseFriend": row.is_close_friend,
        })
    return result
