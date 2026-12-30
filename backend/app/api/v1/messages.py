from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, rate_limit
from app.core.database import get_db
from app.models import DirectMessage, Notification, User
from app.schemas.messaging import DirectMessageCreate
from app.services.moderation_ai import moderate_and_log

router = APIRouter(prefix="/messages", tags=["Direct Messages"])


@router.get("/{peer_id}")
def get_conversation(
    peer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msgs = db.scalars(
        select(DirectMessage)
        .where(
            DirectMessage.moderation_status != "rejected",
            or_(
                and_(DirectMessage.sender_id == current_user.id, DirectMessage.receiver_id == peer_id),
                and_(DirectMessage.sender_id == peer_id, DirectMessage.receiver_id == current_user.id),
            ),
        )
        .order_by(DirectMessage.created_at.asc())
    ).all()

    return [
        {
            "id": m.id,
            "friendId": peer_id,
            "senderId": m.sender_id,
            "content": m.content,
            "text": m.content,
            "sender": "me" if m.sender_id == current_user.id else "other",
            "isMe": m.sender_id == current_user.id,
            "time": m.created_at.strftime("%H:%M"),
        }
        for m in msgs
    ]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("send_dm", limit=60, window_seconds=60))])
def send_message(
    payload: DirectMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    receiver = db.get(User, payload.receiver_id)
    if not receiver:
        raise HTTPException(status_code=404, detail="Recipient not found")

    msg = DirectMessage(
        sender_id=current_user.id,
        receiver_id=payload.receiver_id,
        content=payload.content,
    )
    db.add(msg)
    db.flush()

    mod = moderate_and_log(
        db,
        target_type="direct_message",
        target_id=msg.id,
        author_id=current_user.id,
        text=payload.content,
    )
    msg.moderation_status = mod.decision
    if mod.decision == "rejected":
        db.commit()
        raise HTTPException(status_code=400, detail="Message blocked by automated safety moderation")

    db.add(
        Notification(
            user_id=payload.receiver_id,
            actor_id=current_user.id,
            type="message",
            title="New Message",
            content=f"{current_user.first_name} sent you a message",
            target_type="user",
            target_id=current_user.id,
        )
    )
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "friendId": payload.receiver_id,
        "senderId": msg.sender_id,
        "content": msg.content,
        "text": msg.content,
        "sender": "me",
        "isMe": True,
        "time": msg.created_at.strftime("%H:%M"),
    }
