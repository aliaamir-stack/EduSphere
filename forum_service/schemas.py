from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class ForumPrivacy(str, Enum):
    PUBLIC = "public"
    PRIVATE = "private"

class AccessRequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

# Forum Schemas
class ForumCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    privacy: ForumPrivacy = ForumPrivacy.PUBLIC

class ForumUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    privacy: Optional[ForumPrivacy] = None

class ForumResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    creator_id: str
    privacy: ForumPrivacy
    created_at: datetime
    updated_at: datetime
    is_active: bool
    member_count: int = 0
    
    class Config:
        from_attributes = True

class ForumDetailResponse(ForumResponse):
    members: List[str] = []
    post_count: int = 0

# Forum Post Schemas
class ForumPostCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)

class ForumPostResponse(BaseModel):
    id: str
    forum_id: str
    author_id: str
    content: str
    created_at: datetime
    updated_at: datetime
    is_deleted: bool
    reply_count: int = 0
    
    class Config:
        from_attributes = True

# Forum Reply Schemas
class ForumReplyCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)

class ForumReplyResponse(BaseModel):
    id: str
    post_id: str
    author_id: str
    content: str
    created_at: datetime
    updated_at: datetime
    is_deleted: bool
    
    class Config:
        from_attributes = True

# Access Request Schemas
class AccessRequestCreate(BaseModel):
    message: Optional[str] = Field(None, max_length=500)

class AccessRequestResponse(BaseModel):
    id: str
    forum_id: str
    user_id: str
    status: AccessRequestStatus
    message: Optional[str]
    created_at: datetime
    reviewed_at: Optional[datetime]
    reviewed_by: Optional[str]
    
    class Config:
        from_attributes = True

class AccessRequestApprove(BaseModel):
    approved: bool

# Error Response
class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    status_code: int
