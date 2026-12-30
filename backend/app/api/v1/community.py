from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.core.database import get_db
from app.models import Event, EventInterest, Group, GroupMember, Poll, PollOption, PollVote, User

router = APIRouter(prefix="/community", tags=["Community (Groups, Events, Polls)"])


@router.get("/groups")
def list_groups(viewer: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    groups = db.scalars(select(Group)).all()
    joined_ids = set()
    if viewer:
        joined_ids = set(db.scalars(select(GroupMember.group_id).where(GroupMember.user_id == viewer.id)).all())
    return [
        {
            "id": g.id,
            "name": g.name,
            "description": g.description,
            "category": g.category,
            "members": f"{g.members_count:,}",
            "members_count": g.members_count,
            "is_joined": g.id in joined_ids,
        }
        for g in groups
    ]


@router.post("/groups/{group_id}/join")
def toggle_group_join(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    existing = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == current_user.id))
    if existing:
        db.delete(existing)
        group.members_count = max(0, group.members_count - 1)
        joined = False
    else:
        db.add(GroupMember(group_id=group_id, user_id=current_user.id))
        group.members_count += 1
        joined = True
    db.commit()
    return {"is_joined": joined, "members_count": group.members_count}


@router.get("/events")
def list_events(viewer: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    events = db.scalars(select(Event)).all()
    interested_ids = set()
    if viewer:
        interested_ids = set(db.scalars(select(EventInterest.event_id).where(EventInterest.user_id == viewer.id)).all())
    return [
        {
            "id": e.id,
            "title": e.title,
            "date": e.date_text,
            "location": e.location,
            "interested": e.interested_count,
            "is_interested": e.id in interested_ids,
        }
        for e in events
    ]


@router.post("/events/{event_id}/interest")
def toggle_event_interest(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    existing = db.scalar(select(EventInterest).where(EventInterest.event_id == event_id, EventInterest.user_id == current_user.id))
    if existing:
        db.delete(existing)
        event.interested_count = max(0, event.interested_count - 1)
        interested = False
    else:
        db.add(EventInterest(event_id=event_id, user_id=current_user.id))
        event.interested_count += 1
        interested = True
    db.commit()
    return {"is_interested": interested, "interested": event.interested_count}


@router.get("/poll")
def get_active_poll(viewer: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    poll = db.scalar(select(Poll).where(Poll.is_active == True).limit(1))
    if not poll:
        return None
    options = db.scalars(select(PollOption).where(PollOption.poll_id == poll.id)).all()
    voted_option_id = None
    if viewer:
        vote = db.scalar(select(PollVote).where(PollVote.poll_id == poll.id, PollVote.user_id == viewer.id))
        voted_option_id = vote.option_id if vote else None
    total_votes = sum(o.votes_count for o in options)
    return {
        "id": poll.id,
        "question": poll.question,
        "total_votes": total_votes,
        "voted_option_id": voted_option_id,
        "options": [
            {
                "id": o.id,
                "text": o.text,
                "votes": o.votes_count,
                "percent": round((o.votes_count / total_votes) * 100) if total_votes > 0 else 0,
            }
            for o in options
        ],
    }


@router.post("/poll/{poll_id}/vote/{option_id}")
def vote_poll(
    poll_id: int,
    option_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    option = db.get(PollOption, option_id)
    if not option or option.poll_id != poll_id:
        raise HTTPException(status_code=404, detail="Poll option not found")

    existing = db.scalar(select(PollVote).where(PollVote.poll_id == poll_id, PollVote.user_id == current_user.id))
    if existing:
        if existing.option_id == option_id:
            return get_active_poll(current_user, db)
        old_opt = db.get(PollOption, existing.option_id)
        if old_opt:
            old_opt.votes_count = max(0, old_opt.votes_count - 1)
        existing.option_id = option_id
    else:
        db.add(PollVote(poll_id=poll_id, option_id=option_id, user_id=current_user.id))

    option.votes_count += 1
    db.commit()
    return get_active_poll(current_user, db)
