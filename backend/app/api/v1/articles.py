from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user, rate_limit
from app.core.database import get_db
from app.core.redis import redis_client
from app.models import Article, HistoryItem, Reaction, SavedItem, User
from app.schemas.content import ArticleCreate, ReactionRequest
from app.services.moderation_ai import moderate_and_log

router = APIRouter(prefix="/articles", tags=["Articles"])


def _serialize_article(db: Session, article: Article, viewer_id: Optional[int] = None) -> dict:
    author = db.get(User, article.author_id)
    is_saved = False
    user_reaction = None
    if viewer_id:
        is_saved = (
            db.scalar(
                select(SavedItem.id).where(
                    SavedItem.user_id == viewer_id,
                    SavedItem.target_type == "article",
                    SavedItem.target_id == article.id,
                )
            )
            is not None
        )
        rx = db.scalar(
            select(Reaction).where(
                Reaction.user_id == viewer_id,
                Reaction.target_type == "article",
                Reaction.target_id == article.id,
            )
        )
        user_reaction = rx.reaction_type if rx else None

    return {
        "id": article.id,
        "author_id": article.author_id,
        "author": f"{author.first_name} {author.last_name}".strip() if author else "Author",
        "author_avatar": author.avatar_url if author else None,
        "title": article.title,
        "sub_heading": article.sub_heading,
        "excerpt": article.excerpt or article.content[:140],
        "content": article.content,
        "thumbnail_url": article.thumbnail_url,
        "file_url": article.file_url,
        "category": article.category,
        "tags": article.tags or [],
        "read_time": article.read_time,
        "views": article.views_count,
        "likes": article.likes_count,
        "upvotes": article.upvotes_count,
        "downvotes": article.downvotes_count,
        "comments": article.comments_count,
        "shares": article.shares_count,
        "is_saved": is_saved,
        "user_reaction": user_reaction,
        "moderation_status": article.moderation_status,
        "created_at": article.created_at.isoformat(),
        "time_ago": article.created_at.strftime("%b %d, %Y"),
    }


@router.get("")
def list_articles(
    category: Optional[str] = None,
    search: Optional[str] = None,
    date_filter: Optional[str] = Query(None, alias="date"),
    sort: str = Query("newest"),  # newest, oldest, popular
    author_id: Optional[int] = None,
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = select(Article).where(Article.moderation_status != "rejected")
    if category and category.lower() != "all":
        query = query.where(Article.category.ilike(category))
    if author_id:
        query = query.where(Article.author_id == author_id)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                Article.title.ilike(pattern),
                Article.sub_heading.ilike(pattern),
                Article.content.ilike(pattern),
            )
        )
    if date_filter and date_filter != "all":
        now = datetime.now(timezone.utc)
        if date_filter == "today":
            query = query.where(Article.created_at >= now - timedelta(days=1))
        elif date_filter == "week":
            query = query.where(Article.created_at >= now - timedelta(days=7))
        elif date_filter == "month":
            query = query.where(Article.created_at >= now - timedelta(days=30))

    if sort == "oldest":
        query = query.order_by(Article.created_at.asc())
    elif sort == "popular":
        query = query.order_by(desc(Article.views_count), desc(Article.likes_count))
    else:
        query = query.order_by(desc(Article.created_at))

    articles = db.scalars(query.offset(offset).limit(limit)).all()
    return [_serialize_article(db, a, viewer.id if viewer else None) for a in articles]


@router.get("/{article_id}")
def get_article(
    article_id: int,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    article.views_count += 1
    if viewer:
        db.add(
            HistoryItem(
                user_id=viewer.id,
                target_type="article",
                target_id=article.id,
                title=article.title,
                preview=article.excerpt or article.content[:140],
                action="Read article",
                category=article.category,
                thumbnail_url=article.thumbnail_url,
                read_time=article.read_time,
                views_count=article.views_count,
                likes_count=article.likes_count,
                comments_count=article.comments_count,
            )
        )
    db.commit()
    db.refresh(article)
    return _serialize_article(db, article, viewer.id if viewer else None)


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("create_article", limit=20, window_seconds=60))])
def create_article(
    payload: ArticleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    excerpt = payload.excerpt or payload.content[:160]
    article = Article(
        author_id=current_user.id,
        title=payload.title,
        sub_heading=payload.sub_heading,
        excerpt=excerpt,
        content=payload.content,
        thumbnail_url=payload.thumbnail_url or payload.file_url,
        file_url=payload.file_url,
        category=payload.category,
        tags=payload.tags,
        read_time=payload.read_time,
    )
    db.add(article)
    db.flush()

    mod = moderate_and_log(
        db,
        target_type="article",
        target_id=article.id,
        author_id=current_user.id,
        text=f"{payload.title}\n{payload.sub_heading}\n{payload.content}",
    )
    article.moderation_status = mod.decision
    article.moderation_score = mod.score
    article.moderation_reason = "; ".join(mod.reasons) if mod.reasons else None
    db.commit()
    db.refresh(article)
    redis_client.invalidate_prefix("search:")
    return _serialize_article(db, article, current_user.id)


@router.post("/{article_id}/react")
def react_to_article(
    article_id: int,
    payload: ReactionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    existing = db.scalar(
        select(Reaction).where(
            Reaction.user_id == current_user.id,
            Reaction.target_type == "article",
            Reaction.target_id == article_id,
        )
    )
    if existing and existing.reaction_type == payload.reaction_type:
        db.delete(existing)
        if payload.reaction_type == "upvote":
            article.upvotes_count = max(0, article.upvotes_count - 1)
        elif payload.reaction_type == "downvote":
            article.downvotes_count = max(0, article.downvotes_count - 1)
        else:
            article.likes_count = max(0, article.likes_count - 1)
        user_reaction = None
    else:
        if existing:
            if existing.reaction_type == "upvote":
                article.upvotes_count = max(0, article.upvotes_count - 1)
            elif existing.reaction_type == "downvote":
                article.downvotes_count = max(0, article.downvotes_count - 1)
            else:
                article.likes_count = max(0, article.likes_count - 1)
            existing.reaction_type = payload.reaction_type
        else:
            db.add(
                Reaction(
                    user_id=current_user.id,
                    target_type="article",
                    target_id=article_id,
                    reaction_type=payload.reaction_type,
                )
            )
        if payload.reaction_type == "upvote":
            article.upvotes_count += 1
        elif payload.reaction_type == "downvote":
            article.downvotes_count += 1
        else:
            article.likes_count += 1
        user_reaction = payload.reaction_type

    db.commit()
    return {
        "likes": article.likes_count,
        "upvotes": article.upvotes_count,
        "downvotes": article.downvotes_count,
        "user_reaction": user_reaction,
    }


@router.post("/{article_id}/share")
def share_article(article_id: int, db: Session = Depends(get_db)):
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    article.shares_count += 1
    db.commit()
    return {"shares": article.shares_count}
