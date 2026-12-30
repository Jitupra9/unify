from typing import Optional
from pydantic import BaseModel, Field


class DirectMessageCreate(BaseModel):
    receiver_id: int
    content: str = Field(min_length=1, max_length=3000)


class AnonymousRoomJoin(BaseModel):
    room_code: str = Field(min_length=3, max_length=32)


class AnonymousMessageCreate(BaseModel):
    room_code: str
    anon_user_id: str
    anon_name: str = "Stranger"
    content: str = Field(min_length=1, max_length=2000)
    msg_type: str = "text"


class ReportCreate(BaseModel):
    report_type: str = "technical"  # technical, copyright, content
    category: str = "General"
    priority: str = "medium"
    target_url: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    message: str = Field(min_length=5, max_length=5000)
    attachments: list[dict] = []


class ReportReview(BaseModel):
    status: str  # Pending, In Progress, Resolved, Dismissed
    response: str = ""


class SupportTicketCreate(BaseModel):
    department: str = "General Support"
    subject: str = "Support Request"
    message: str = Field(min_length=5, max_length=5000)


class ModerationDecisionRequest(BaseModel):
    decision: str  # approved, flagged, rejected
    review_note: Optional[str] = None
