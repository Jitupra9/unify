from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    username: str = Field(min_length=2, max_length=64)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    phone: str = ""


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class RefreshRequest(BaseModel):
    refresh_token: str


class UserSummary(BaseModel):
    id: int
    username: str
    email: str
    first_name: str
    last_name: str
    role: str
    is_premium: bool
    is_online: bool
    avatar_url: Optional[str] = None
    job_role: str = "Member"
    bio: str = ""

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserSummary


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class UserProfileResponse(UserSummary):
    gender: str = ""
    phone: str = ""
    secondary_email: str = ""
    company: str = ""
    location: str = ""
    website: str = ""
    available_hours: str = ""
    status_text: str = ""
    skills: list[str] = []
    social_links: list[dict] = []
    followers_count: int = 0
    following_count: int = 0
    posts_count: int = 0
    is_following: bool = False
    created_at: datetime
