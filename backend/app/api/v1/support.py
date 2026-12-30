from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.core.database import get_db
from app.models import SupportTicket, User
from app.schemas.messaging import SupportTicketCreate

router = APIRouter(prefix="/support", tags=["Support Center"])

SUPPORT_TEAMS = [
    {
        "title": "Technical Support",
        "description": "Get help with platform issues, bugs, and technical difficulties",
        "contact": "tech@unify.app",
        "responseTime": "< 2 hours",
    },
    {
        "title": "Account & Billing",
        "description": "Assistance with account settings, subscriptions, and security",
        "contact": "accounts@unify.app",
        "responseTime": "< 4 hours",
    },
    {
        "title": "Trust & Safety",
        "description": "Report abuse, policy violations, or AI moderation appeals",
        "contact": "safety@unify.app",
        "responseTime": "< 1 hour",
    },
]

FAQS = [
    {
        "question": "How does Unify's AI moderation work?",
        "answer": "Every post, article, opinion, comment, and anonymous chat message is scored in real time for toxicity, spam, and PII exposure. Flagged items are routed to human moderators.",
    },
    {
        "question": "How do I switch between Public and Anonymous mode?",
        "answer": "Use the Public / Anonymous toggle in the top header (or Anonymous tab on mobile) to enter ephemeral anonymous rooms.",
    },
    {
        "question": "Can I export my personal data and activity history?",
        "answer": "Yes! Go to Settings -> Data & Privacy -> Export Data to download a JSON archive of your profile and preferences.",
    },
    {
        "question": "How do I enable Two-Factor Authentication?",
        "answer": "Open Settings -> Security -> Two-Factor Authentication and save your generated backup codes.",
    },
]


@router.get("/info")
def get_support_info(q: Optional[str] = Query(None)):
    faqs = FAQS
    if q:
        ql = q.lower()
        faqs = [f for f in FAQS if ql in f["question"].lower() or ql in f["answer"].lower()]
    return {
        "teams": SUPPORT_TEAMS,
        "faqs": faqs,
    }


@router.get("/tickets")
def list_my_tickets(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(SupportTicket).where(SupportTicket.user_id == current_user.id).order_by(desc(SupportTicket.created_at))
    ).all()
    return [
        {
            "id": t.id,
            "department": t.department,
            "subject": t.subject,
            "message": t.message,
            "status": t.status,
            "response": t.response,
            "created_at": t.created_at.isoformat(),
        }
        for t in rows
    ]


@router.post("/tickets", status_code=status.HTTP_201_CREATED)
def create_support_ticket(
    payload: SupportTicketCreate,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    ticket = SupportTicket(
        user_id=viewer.id if viewer else None,
        department=payload.department,
        subject=payload.subject,
        message=payload.message,
        status="open",
        response="Support ticket received. A specialist will reply shortly.",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return {
        "id": ticket.id,
        "department": ticket.department,
        "subject": ticket.subject,
        "message": ticket.message,
        "status": ticket.status,
        "response": ticket.response,
        "created_at": ticket.created_at.isoformat(),
    }
