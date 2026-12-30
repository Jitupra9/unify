from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models import Report, User
from app.schemas.messaging import ReportCreate, ReportReview

router = APIRouter(prefix="/reports", tags=["Reports"])


def _serialize_report(r: Report) -> dict:
    return {
        "id": r.id,
        "type": r.report_type.capitalize(),
        "category": r.category,
        "status": r.status,
        "date": r.created_at.strftime("%Y-%m-%d"),
        "message": r.message,
        "response": r.response or "Under review by moderation team",
        "priority": r.priority.capitalize(),
        "target_url": r.target_url,
        "attachments": r.attachments or [],
    }


@router.get("")
def list_my_reports(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role in ("admin", "moderator"):
        rows = db.scalars(select(Report).order_by(desc(Report.created_at))).all()
    else:
        rows = db.scalars(
            select(Report).where(Report.reporter_id == current_user.id).order_by(desc(Report.created_at))
        ).all()
    return [_serialize_report(r) for r in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = Report(
        reporter_id=current_user.id,
        report_type=payload.report_type.lower(),
        category=payload.category,
        priority=payload.priority.lower(),
        target_url=payload.target_url,
        target_type=payload.target_type,
        target_id=payload.target_id,
        message=payload.message,
        attachments=payload.attachments,
        status="Pending",
        response="Your report has been queued for review.",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return _serialize_report(report)


@router.put("/{report_id}/review", dependencies=[Depends(require_roles("admin", "moderator"))])
def review_report(
    report_id: int,
    payload: ReportReview,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    report.status = payload.status
    report.response = payload.response
    report.reviewed_by_id = current_user.id
    db.commit()
    db.refresh(report)
    return _serialize_report(report)
