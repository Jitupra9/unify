from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import HistoryItem, User
from app.schemas.content import BulkIdsRequest, HistoryCreateRequest

router = APIRouter(prefix="/history", tags=["History"])


def _serialize_history(h: HistoryItem) -> dict:
    return {
        "id": h.id,
        "type": h.target_type,
        "target_id": h.target_id,
        "title": h.title,
        "preview": h.preview,
        "action": h.action,
        "details": h.details,
        "date": h.created_at.strftime("%Y-%m-%d %H:%M"),
        "views": h.views_count,
        "likes": h.likes_count,
        "comments": h.comments_count,
        "category": h.category,
        "images": h.thumbnail_url,
        "readTime": h.read_time,
        "duration": h.duration,
        "watchedPercent": h.watched_percent,
        "isFavorite": h.is_favorite,
        "isTrending": h.is_trending,
    }


@router.get("")
def list_history(
    type_filter: Optional[str] = Query(None, alias="type"),
    category: Optional[str] = None,
    date_filter: Optional[str] = Query(None, alias="date"),
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(HistoryItem).where(HistoryItem.user_id == current_user.id)
    if type_filter and type_filter != "all":
        query = query.where(HistoryItem.target_type == type_filter)
    if category and category.lower() != "all":
        query = query.where(HistoryItem.category.ilike(category))
    if search:
        p = f"%{search}%"
        query = query.where(
            or_(
                HistoryItem.title.ilike(p),
                HistoryItem.preview.ilike(p),
                HistoryItem.action.ilike(p),
                HistoryItem.category.ilike(p),
            )
        )
    if date_filter and date_filter != "all-time":
        now = datetime.now(timezone.utc)
        if date_filter == "today":
            query = query.where(HistoryItem.created_at >= now - timedelta(days=1))
        elif date_filter == "week":
            query = query.where(HistoryItem.created_at >= now - timedelta(days=7))
        elif date_filter == "month":
            query = query.where(HistoryItem.created_at >= now - timedelta(days=30))
        elif date_filter == "year":
            query = query.where(HistoryItem.created_at >= now - timedelta(days=365))

    rows = db.scalars(query.order_by(desc(HistoryItem.created_at))).all()
    return [_serialize_history(r) for r in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def record_history(
    payload: HistoryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = HistoryItem(
        user_id=current_user.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        title=payload.title,
        preview=payload.preview,
        action=payload.action,
        details=payload.details,
        category=payload.category,
        thumbnail_url=payload.thumbnail_url,
        read_time=payload.read_time,
        duration=payload.duration,
        watched_percent=payload.watched_percent,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _serialize_history(item)


@router.post("/{history_id}/favorite")
def toggle_favorite(
    history_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.get(HistoryItem, history_id)
    if not item or item.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="History item not found")
    item.is_favorite = not item.is_favorite
    db.commit()
    return {"id": item.id, "isFavorite": item.is_favorite}


@router.post("/bulk-delete")
def bulk_delete_history(
    payload: BulkIdsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(HistoryItem).where(HistoryItem.user_id == current_user.id, HistoryItem.id.in_(payload.ids))
    ).all()
    for row in rows:
        db.delete(row)
    db.commit()
    return {"deleted": len(rows)}
