from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Notification, User

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(50)
    ).all()

    results = []
    for n in rows:
        actor = db.get(User, n.actor_id) if n.actor_id else None
        results.append({
            "id": n.id,
            "type": n.type,
            "user": f"{actor.first_name} {actor.last_name}".strip() if actor else "System",
            "avatar": (actor.avatar_url or f"{actor.first_name[:1]}{actor.last_name[:1]}".upper()) if actor else "S",
            "title": n.title,
            "content": n.content,
            "target_type": n.target_type,
            "target_id": n.target_id,
            "time": n.created_at.strftime("%b %d, %H:%M"),
            "read": n.is_read,
        })
    return results


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.get(Notification, notification_id)
    if not n or n.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"success": True}


@router.post("/read-all")
def mark_all_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Notification).where(Notification.user_id == current_user.id, Notification.is_read == False)
    ).all()
    for n in rows:
        n.is_read = True
    db.commit()
    return {"marked": len(rows)}
