from typing import Optional
from pydantic import BaseModel, Field


class PostCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    media_url: Optional[str] = None
    media_type: str = "text"  # text, image, video, reel
    thumbnail_url: Optional[str] = None
    category: str = "General"
    tags: list[str] = []


class ArticleCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    sub_heading: str = ""
    excerpt: str = ""
    content: str = Field(min_length=10)
    thumbnail_url: Optional[str] = None
    file_url: Optional[str] = None
    category: str = "Tech"
    tags: list[str] = []
    read_time: str = "5 min read"


class OpinionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    body: str = Field(min_length=5)
    category: str = "tech"
    tags: list[str] = []
    media: list[str] = []
    links: list[str] = []


class CommentCreate(BaseModel):
    target_type: str  # post, article, opinion
    target_id: int
    content: str = Field(min_length=1, max_length=2000)
    parent_id: Optional[int] = None


class ReactionRequest(BaseModel):
    reaction_type: str = "like"  # like, upvote, downvote, dislike


class SaveToggleRequest(BaseModel):
    target_type: str  # post, article, opinion, video
    target_id: int


class HistoryCreateRequest(BaseModel):
    target_type: str
    target_id: int
    title: str = ""
    preview: str = ""
    action: str = "Viewed"
    details: str = ""
    category: str = "General"
    thumbnail_url: Optional[str] = None
    read_time: Optional[str] = None
    duration: Optional[str] = None
    watched_percent: int = 100


class BulkIdsRequest(BaseModel):
    ids: list[int]


class AISuggestRequest(BaseModel):
    title: str = ""
    body: str = ""
