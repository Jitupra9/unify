from typing import Any, Optional
from pydantic import BaseModel, Field


class PersonalInfoUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    secondary_email: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    job_role: Optional[str] = None
    bio: Optional[str] = None
    website: Optional[str] = None
    available_hours: Optional[str] = None
    status_text: Optional[str] = None
    avatar_url: Optional[str] = None


class SkillsUpdate(BaseModel):
    skills: list[str]


class SocialLinksUpdate(BaseModel):
    social_links: list[dict[str, str]]


class SettingsUpdate(BaseModel):
    two_factor_auth: Optional[bool] = None
    login_alerts: Optional[bool] = None
    activity_status: Optional[bool] = None
    push_notifications: Optional[bool] = None
    email_notifications: Optional[bool] = None
    message_alerts: Optional[bool] = None
    weekly_digest: Optional[bool] = None
    auto_play_videos: Optional[bool] = None
    restricted_mode: Optional[bool] = None
    sound_effects: Optional[bool] = None
    allow_messages: Optional[str] = None
    comment_filter: Optional[str] = None
    post_privacy: Optional[str] = None
    content_filter: Optional[str] = None
    theme: Optional[str] = None
    language: Optional[str] = None
    extra_settings: Optional[dict[str, Any]] = None


class EmailUpdate(BaseModel):
    email: str = Field(min_length=4)


class PhoneUpdate(BaseModel):
    phone: str = Field(min_length=4)
