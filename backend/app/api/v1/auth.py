from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, rate_limit
from app.core.database import get_db
from app.core.redis import redis_client
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User, UserSession, UserSettings
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserSummary,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


def _split_name(full_name: str) -> tuple[str, str]:
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "User", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("auth_register", limit=20, window_seconds=60))])
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    existing = db.scalar(
        select(User).where(or_(User.email == payload.email.lower(), User.username == payload.username.lower()))
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already registered",
        )

    first_name, last_name = _split_name(payload.full_name)
    user = User(
        username=payload.username.lower().strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        first_name=first_name,
        last_name=last_name,
        phone=payload.phone,
        is_online=True,
    )
    db.add(user)
    db.flush()

    db.add(
        UserSettings(
            user_id=user.id,
            backup_codes=["UNIFY-1042", "UNIFY-5581", "UNIFY-9034", "UNIFY-2476"],
        )
    )
    db.add(
        UserSession(
            user_id=user.id,
            device_name=request.headers.get("user-agent", "Client")[:100],
            device_type="mobile" if "Expo" in request.headers.get("user-agent", "") else "desktop",
            location="Local",
            ip_address=request.client.host if request.client else "127.0.0.1",
            is_current=True,
        )
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token(user.id, role=user.role)
    refresh_token = create_refresh_token(user.id, role=user.role)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserSummary.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(rate_limit("auth_login", limit=30, window_seconds=60))])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower().strip()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")

    user.is_online = True
    db.add(
        UserSession(
            user_id=user.id,
            device_name=request.headers.get("user-agent", "Client")[:100],
            device_type="mobile" if "Expo" in request.headers.get("user-agent", "") else "desktop",
            location="Active Session",
            ip_address=request.client.host if request.client else "127.0.0.1",
            is_current=True,
        )
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token(user.id, role=user.role)
    refresh_token = create_refresh_token(user.id, role=user.role)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserSummary.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    jti = decoded.get("jti")
    if jti and redis_client.is_token_blacklisted(jti):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked")

    user = db.get(User, int(decoded["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    access_token = create_access_token(user.id, role=user.role)
    new_refresh = create_refresh_token(user.id, role=user.role)
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        user=UserSummary.model_validate(user),
    )


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials and credentials.credentials:
        try:
            decoded = decode_token(credentials.credentials)
            jti = decoded.get("jti")
            exp = decoded.get("exp", 0)
            ttl = max(60, int(exp - datetime.now(timezone.utc).timestamp()))
            if jti:
                redis_client.blacklist_token(jti, ttl)
        except Exception:
            pass

    current_user.is_online = False
    db.commit()
    return {"success": True, "message": "Logged out successfully"}


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)):
    return UserSummary.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"success": True, "message": "Password updated successfully"}
