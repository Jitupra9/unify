from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.redis import redis_client
from app.models import Article, Opinion, Post, User

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("/suggestions")
def search_suggestions(q: str = Query("", min_length=0), db: Session = Depends(get_db)):
    query = q.strip()
    if not query:
        return {"success": True, "results": {"articles": [], "users": [], "videos": [], "opinions": []}}

    cache_key = f"search:{query.lower()}"
    cached = redis_client.get_json(cache_key)
    if cached is not None:
        return cached

    pattern = f"%{query}%"
    articles = db.scalars(
        select(Article)
        .where(Article.moderation_status != "rejected", or_(Article.title.ilike(pattern), Article.category.ilike(pattern)))
        .limit(5)
    ).all()
    users = db.scalars(
        select(User)
        .where(
            User.is_active == True,
            or_(User.first_name.ilike(pattern), User.last_name.ilike(pattern), User.username.ilike(pattern)),
        )
        .limit(5)
    ).all()
    videos = db.scalars(
        select(Post)
        .where(Post.media_type.in_(["video", "reel"]), Post.moderation_status != "rejected", Post.content.ilike(pattern))
        .limit(5)
    ).all()
    opinions = db.scalars(
        select(Opinion)
        .where(Opinion.moderation_status != "rejected", or_(Opinion.title.ilike(pattern), Opinion.body.ilike(pattern)))
        .limit(5)
    ).all()

    payload = {
        "success": True,
        "results": {
            "articles": [{"id": a.id, "title": a.title, "category": a.category} for a in articles],
            "users": [
                {
                    "id": u.id,
                    "name": f"{u.first_name} {u.last_name}".strip(),
                    "username": u.username,
                    "role": u.job_role,
                }
                for u in users
            ],
            "videos": [{"id": v.id, "title": v.content[:80], "category": v.category} for v in videos],
            "opinions": [{"id": o.id, "title": o.title, "category": o.category} for o in opinions],
        },
    }
    redis_client.set_json(cache_key, payload, ttl_seconds=45)
    return payload
