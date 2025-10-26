from sqlalchemy import Column, String, Integer, DateTime, Boolean, Text, ForeignKey, Enum, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
from datetime import datetime
import enum

# Association table for forum members
forum_members = Table(
    'forum_members',
    Base.metadata,
    Column('forum_id', String, ForeignKey('forums.id', ondelete='CASCADE')),
    Column('user_id', String, ForeignKey('users.id', ondelete='CASCADE')),
    Column('joined_at', DateTime, default=func.now()),
)

class ForumPrivacyEnum(str, enum.Enum):
    PUBLIC = "public"
    PRIVATE = "private"

class AccessRequestStatusEnum(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class Forum(Base):
    __tablename__ = "forums"
    
    id = Column(String, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    creator_id = Column(String, nullable=False, index=True)
    privacy = Column(Enum(ForumPrivacyEnum), default=ForumPrivacyEnum.PUBLIC, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    members = relationship("User", secondary=forum_members, backref="forums")
    posts = relationship("ForumPost", back_populates="forum", cascade="all, delete-orphan")
    access_requests = relationship("AccessRequest", back_populates="forum", cascade="all, delete-orphan")

class ForumPost(Base):
    __tablename__ = "forum_posts"
    
    id = Column(String, primary_key=True, index=True)
    forum_id = Column(String, ForeignKey('forums.id', ondelete='CASCADE'), nullable=False, index=True)
    author_id = Column(String, nullable=False, index=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    forum = relationship("Forum", back_populates="posts")
    replies = relationship("ForumReply", back_populates="post", cascade="all, delete-orphan")

class ForumReply(Base):
    __tablename__ = "forum_replies"
    
    id = Column(String, primary_key=True, index=True)
    post_id = Column(String, ForeignKey('forum_posts.id', ondelete='CASCADE'), nullable=False, index=True)
    author_id = Column(String, nullable=False, index=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    post = relationship("ForumPost", back_populates="replies")

class AccessRequest(Base):
    __tablename__ = "access_requests"
    
    id = Column(String, primary_key=True, index=True)
    forum_id = Column(String, ForeignKey('forums.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    status = Column(Enum(AccessRequestStatusEnum), default=AccessRequestStatusEnum.PENDING, nullable=False)
    message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    reviewed_at = Column(DateTime, nullable=True)
    reviewed_by = Column(String, nullable=True)
    
    # Relationships
    forum = relationship("Forum", back_populates="access_requests")

class User(Base):
    """User model for forum service (synced from auth service)"""
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)  # student, admin
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
