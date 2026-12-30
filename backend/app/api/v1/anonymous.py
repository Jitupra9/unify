import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import rate_limit
from app.core.database import get_db
from app.core.redis import redis_client
from app.models import AnonymousMessage, AnonymousRoom
from app.schemas.messaging import AnonymousMessageCreate, AnonymousRoomJoin
from app.services.moderation_ai import moderate_and_log

router = APIRouter(prefix="/anonymous", tags=["Anonymous Mode"])


@router.post("/rooms", dependencies=[Depends(rate_limit("anon_room", limit=30, window_seconds=60))])
def create_one_time_room(anon_user_id: str = "anon-host", db: Session = Depends(get_db)):
    room_code = secrets.token_hex(4)
    room = AnonymousRoom(
        room_code=room_code,
        created_by_anon_id=anon_user_id,
        status="active",
        participants_count=1,
    )
    db.add(room)
    db.add(
        AnonymousMessage(
            room_code=room_code,
            anon_user_id="system",
            anon_name="System",
            content=f"One-time anonymous room {room_code} created. Share the link to connect.",
            msg_type="system",
        )
    )
    db.commit()
    return {"room_code": room_code, "status": room.status}


@router.post("/rooms/join")
def join_room(payload: AnonymousRoomJoin, db: Session = Depends(get_db)):
    code = payload.room_code.strip().split("/")[-1]
    room = db.scalar(select(AnonymousRoom).where(AnonymousRoom.room_code == code))
    if not room:
        room = AnonymousRoom(room_code=code, created_by_anon_id="anon-join", status="active", participants_count=2)
        db.add(room)
    else:
        room.participants_count += 1
        room.status = "active"
    db.add(
        AnonymousMessage(
            room_code=code,
            anon_user_id="system",
            anon_name="System",
            content="Connected via link. You are now in an anonymous chat.",
            msg_type="system",
        )
    )
    db.commit()
    return {"room_code": code, "status": room.status, "participants": room.participants_count}


@router.post("/match")
def find_random_match(anon_user_id: str = "anon-guest", db: Session = Depends(get_db)):
    waiting_code = redis_client.raw.rpop("anon:match_queue")
    if waiting_code:
        room = db.scalar(select(AnonymousRoom).where(AnonymousRoom.room_code == waiting_code))
        if room:
            room.participants_count = 2
            room.status = "active"
            db.add(
                AnonymousMessage(
                    room_code=waiting_code,
                    anon_user_id="system",
                    anon_name="System",
                    content="Connected with a random stranger! Say hello.",
                    msg_type="system",
                )
            )
            db.commit()
            return {"room_code": waiting_code, "matched": True}

    code = secrets.token_hex(4)
    room = AnonymousRoom(room_code=code, created_by_anon_id=anon_user_id, status="active", participants_count=1)
    db.add(room)
    db.add(
        AnonymousMessage(
            room_code=code,
            anon_user_id="system",
            anon_name="System",
            content="Connected to anonymous lounge. Waiting or chatting live.",
            msg_type="system",
        )
    )
    db.commit()
    redis_client.raw.lpush("anon:match_queue", code)
    return {"room_code": code, "matched": True}


@router.get("/rooms/{room_code}/messages")
def get_room_messages(room_code: str, db: Session = Depends(get_db)):
    msgs = db.scalars(
        select(AnonymousMessage)
        .where(AnonymousMessage.room_code == room_code, AnonymousMessage.moderation_status != "rejected")
        .order_by(AnonymousMessage.created_at.asc())
    ).all()
    return [
        {
            "id": str(m.id),
            "userId": m.anon_user_id,
            "userName": m.anon_name,
            "content": m.content,
            "type": m.msg_type,
            "timestamp": m.created_at.isoformat(),
        }
        for m in msgs
    ]


@router.post("/rooms/{room_code}/messages", dependencies=[Depends(rate_limit("anon_msg", limit=60, window_seconds=60))])
def send_room_message(room_code: str, payload: AnonymousMessageCreate, db: Session = Depends(get_db)):
    msg = AnonymousMessage(
        room_code=room_code,
        anon_user_id=payload.anon_user_id,
        anon_name=payload.anon_name,
        content=payload.content,
        msg_type=payload.msg_type,
    )
    db.add(msg)
    db.flush()

    mod = moderate_and_log(
        db,
        target_type="anonymous_message",
        target_id=msg.id,
        author_id=None,
        text=payload.content,
    )
    msg.moderation_status = mod.decision
    if mod.decision == "rejected":
        db.commit()
        raise HTTPException(status_code=400, detail="Anonymous message blocked by AI safety filter")

    db.commit()
    db.refresh(msg)
    return {
        "id": str(msg.id),
        "userId": msg.anon_user_id,
        "userName": msg.anon_name,
        "content": msg.content,
        "type": msg.msg_type,
        "timestamp": msg.created_at.isoformat(),
    }
