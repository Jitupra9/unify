from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Article, Opinion, Post, SavedItem, User
from app.schemas.content import SaveToggleRequest

router = APIRouter(prefix="/saved", tags=["Saved Items"])


@router.get("")
def list_saved_items(
    type_filter: Optional[str] = Query(None, alias="type"),  # article, video, opinion, post
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(SavedItem).where(SavedItem.user_id == current_user.id)
    if type_filter and type_filter != "all":
        query = query.where(SavedItem.target_type == type_filter)
    rows = db.scalars(query.order_by(desc(SavedItem.created_at))).all()

    items = []
    for row in rows:
        item_data = None
        if row.target_type == "article":
            art = db.get(Article, row.target_id)
            if art:
                author = db.get(User, art.author_id)
                item_data = {
                    "saved_id": row.id,
                    "target_type": "article",
                    "target_id": art.id,
                    "title": art.title,
                    "description": art.excerpt or art.content[:140],
                    "category": art.category,
                    "thumbnail_url": art.thumbnail_url,
                    "author": f"{author.first_name} {author.last_name}".strip() if author else "Author",
                    "views": art.views_count,
                    "likes": art.likes_count,
                    "saved_at": row.created_at.isoformat(),
                }
        elif row.target_type in ("video", "post"):
            post = db.get(Post, row.target_id)
            if post:
                author = db.get(User, post.author_id)
                item_data = {
                    "saved_id": row.id,
                    "target_type": row.target_type,
                    "target_id": post.id,
                    "title": post.content[:80],
                    "description": post.content,
                    "category": post.category,
                    "thumbnail_url": post.thumbnail_url or post.media_url,
                    "author": f"{author.first_name} {author.last_name}".strip() if author else "Creator",
                    "views": post.views_count,
                    "likes": post.likes_count,
                    "saved_at": row.created_at.isoformat(),
                }
        elif row.target_type == "opinion":
            op = db.get(Opinion, row.target_id)
            if op:
                author = db.get(User, op.author_id)
                item_data = {
                    "saved_id": row.id,
                    "target_type": "opinion",
                    "target_id": op.id,
                    "title": op.title,
                    "description": op.body[:140],
                    "category": op.category,
                    "thumbnail_url": None,
                    "author": f"{author.first_name} {author.last_name}".strip() if author else "Author",
                    "views": op.views_count,
                    "likes": op.likes_count,
                    "saved_at": row.created_at.isoformat(),
                }

        if item_data:
            if search:
                s = search.lower()
                if s not in item_data["title"].lower() and s not in item_data["description"].lower():
                    continue
            items.append(item_data)

    return items


@router.post("/toggle")
def toggle_saved_item(
    payload: SaveToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.scalar(
        select(SavedItem).where(
            SavedItem.user_id == current_user.id,
            SavedItem.target_type == payload.target_type,
            SavedItem.target_id == payload.target_id,
        )
    )
    if existing:
        db.delete(existing)
        if payload.target_type == "opinion":
            op = db.get(Opinion, payload.target_id)
            if op:
                op.saves_count = max(0, op.saves_count - 1)
        db.commit()
        return {"saved": False}

    db.add(
        SavedItem(
            user_id=current_user.id,
            target_type=payload.target_type,
            target_id=payload.target_id,
        )
    )
    if payload.target_type == "opinion":
        op = db.get(Opinion, payload.target_id)
        if op:
            op.saves_count += 1
    db.commit()
    return {"saved": True}
