from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import BlockedUser, MutedUser, User, UserSession, UserSettings
from app.schemas.user import EmailUpdate, PhoneUpdate, SettingsUpdate

router = APIRouter(prefix="/settings", tags=["Settings"])


def _ensure_settings(db: Session, user_id: int) -> UserSettings:
    st = db.scalar(select(UserSettings).where(UserSettings.user_id == user_id))
    if not st:
        st = UserSettings(user_id=user_id, backup_codes=["UNIFY-8492", "UNIFY-3910", "UNIFY-7741", "UNIFY-5208"])
        db.add(st)
        db.commit()
        db.refresh(st)
    return st


def _serialize_settings(db: Session, user: User, st: UserSettings) -> dict:
    blocked_rows = db.scalars(select(BlockedUser).where(BlockedUser.user_id == user.id)).all()
    muted_rows = db.scalars(select(MutedUser).where(MutedUser.user_id == user.id)).all()
    sessions = db.scalars(select(UserSession).where(UserSession.user_id == user.id)).all()

    return {
        "email": user.email,
        "phone": user.phone,
        "two_factor_auth": st.two_factor_auth,
        "login_alerts": st.login_alerts,
        "activity_status": st.activity_status,
        "push_notifications": st.push_notifications,
        "email_notifications": st.email_notifications,
        "message_alerts": st.message_alerts,
        "weekly_digest": st.weekly_digest,
        "auto_play_videos": st.auto_play_videos,
        "restricted_mode": st.restricted_mode,
        "sound_effects": st.sound_effects,
        "allow_messages": st.allow_messages,
        "comment_filter": st.comment_filter,
        "post_privacy": st.post_privacy,
        "content_filter": st.content_filter,
        "theme": st.theme,
        "language": st.language,
        "backup_codes": st.backup_codes or [],
        "extra_settings": st.extra_settings or {},
        "blocked_users": [r.target_user_id for r in blocked_rows],
        "muted_users": [r.target_user_id for r in muted_rows],
        "sessions": [
            {
                "id": s.id,
                "device_name": s.device_name,
                "device_type": s.device_type,
                "location": s.location,
                "ip_address": s.ip_address,
                "is_current": s.is_current,
                "last_active": s.last_active.isoformat(),
            }
            for s in sessions
        ],
    }


@router.get("")
def get_settings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    st = _ensure_settings(db, current_user.id)
    return _serialize_settings(db, current_user, st)


@router.put("")
def update_settings(
    payload: SettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    st = _ensure_settings(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "extra_settings" and isinstance(value, dict):
            merged = dict(st.extra_settings or {})
            merged.update(value)
            st.extra_settings = merged
        else:
            setattr(st, field, value)
    db.commit()
    db.refresh(st)
    return _serialize_settings(db, current_user, st)


@router.put("/email")
def update_email(
    payload: EmailUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(User).where(User.email == payload.email.lower().strip(), User.id != current_user.id))
    if existing:
        raise HTTPException(status_code=409, detail="Email already in use")
    current_user.email = payload.email.lower().strip()
    db.commit()
    return {"success": True, "email": current_user.email}


@router.put("/phone")
def update_phone(
    payload: PhoneUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.phone = payload.phone.strip()
    db.commit()
    return {"success": True, "phone": current_user.phone}


@router.post("/sessions/{session_id}/revoke")
def revoke_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = db.get(UserSession, session_id)
    if not sess or sess.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(sess)
    db.commit()
    return {"success": True}


@router.get("/export-data")
def export_user_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    st = _ensure_settings(db, current_user.id)
    return {
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "first_name": current_user.first_name,
            "last_name": current_user.last_name,
            "bio": current_user.bio,
            "skills": current_user.skills,
            "social_links": current_user.social_links,
        },
        "settings": _serialize_settings(db, current_user, st),
    }


@router.delete("/account")
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.is_active = False
    db.commit()
    return {"success": True, "message": "Account deactivated"}
