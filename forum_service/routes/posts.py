from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import Forum, ForumPost, ForumReply, User, forum_members, ForumPrivacyEnum
from schemas import ForumPostCreate, ForumPostResponse, ForumReplyCreate, ForumReplyResponse
from utils.exceptions import ForumNotFound, UnauthorizedAccess, NotMember, PrivateForumAccess, ForumPostNotFound, ForumReplyNotFound
from utils.jwt_handler import get_user_from_token
from utils.n8n_webhook import trigger_webhook
import uuid
from typing import List

router = APIRouter(prefix="/forums", tags=["posts"])

async def get_current_user(authorization: str = None) -> str:
    """Extract user from authorization header"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    token = authorization.split(" ")[1]
    return get_user_from_token(token)

@router.post("/{forum_id}/posts", response_model=ForumPostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    forum_id: str,
    post_data: ForumPostCreate,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Create a post in forum (members only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        # Check membership
        is_member = any(member.id == user_id for member in forum.members)
        if not is_member:
            raise NotMember()
        
        post_id = str(uuid.uuid4())
        new_post = ForumPost(
            id=post_id,
            forum_id=forum_id,
            author_id=user_id,
            content=post_data.content
        )
        
        db.add(new_post)
        await db.commit()
        await db.refresh(new_post)
        
        await trigger_webhook("forum.post_created", {
            "forum_id": forum_id,
            "post_id": post_id
        }, user_id)
        
        return ForumPostResponse(
            id=new_post.id,
            forum_id=new_post.forum_id,
            author_id=new_post.author_id,
            content=new_post.content,
            created_at=new_post.created_at,
            updated_at=new_post.updated_at,
            is_deleted=new_post.is_deleted,
            reply_count=0
        )
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{forum_id}/posts", response_model=List[ForumPostResponse])
async def get_posts(
    forum_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Get posts from forum (members only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        # Check membership
        is_member = any(member.id == user_id for member in forum.members)
        if not is_member:
            raise NotMember()
        
        posts_result = await db.execute(
            select(ForumPost).where(
                (ForumPost.forum_id == forum_id) &
                (ForumPost.is_deleted == False)
            ).offset(skip).limit(limit)
        )
        posts = posts_result.scalars().all()
        
        response = []
        for post in posts:
            reply_count = len([r for r in post.replies if not r.is_deleted])
            response.append(ForumPostResponse(
                id=post.id,
                forum_id=post.forum_id,
                author_id=post.author_id,
                content=post.content,
                created_at=post.created_at,
                updated_at=post.updated_at,
                is_deleted=post.is_deleted,
                reply_count=reply_count
            ))
        
        return response
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{forum_id}/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    forum_id: str,
    post_id: str,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Delete post (author or forum creator only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        post_result = await db.execute(select(ForumPost).where(ForumPost.id == post_id))
        post = post_result.scalar_one_or_none()
        if not post:
            raise ForumPostNotFound()
        
        if post.author_id != user_id and forum.creator_id != user_id:
            raise UnauthorizedAccess("Only author or forum creator can delete post")
        
        post.is_deleted = True
        await db.commit()
        
        await trigger_webhook("forum.post_deleted", {
            "forum_id": forum_id,
            "post_id": post_id
        }, user_id)
        
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/{forum_id}/posts/{post_id}/replies", response_model=ForumReplyResponse, status_code=status.HTTP_201_CREATED)
async def create_reply(
    forum_id: str,
    post_id: str,
    reply_data: ForumReplyCreate,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Create reply to post (members only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        # Check membership
        is_member = any(member.id == user_id for member in forum.members)
        if not is_member:
            raise NotMember()
        
        post_result = await db.execute(select(ForumPost).where(ForumPost.id == post_id))
        post = post_result.scalar_one_or_none()
        if not post:
            raise ForumPostNotFound()
        
        reply_id = str(uuid.uuid4())
        new_reply = ForumReply(
            id=reply_id,
            post_id=post_id,
            author_id=user_id,
            content=reply_data.content
        )
        
        db.add(new_reply)
        await db.commit()
        await db.refresh(new_reply)
        
        await trigger_webhook("forum.reply_created", {
            "forum_id": forum_id,
            "post_id": post_id,
            "reply_id": reply_id
        }, user_id)
        
        return ForumReplyResponse.from_orm(new_reply)
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{forum_id}/posts/{post_id}/replies", response_model=List[ForumReplyResponse])
async def get_replies(
    forum_id: str,
    post_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Get replies to post (members only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        # Check membership
        is_member = any(member.id == user_id for member in forum.members)
        if not is_member:
            raise NotMember()
        
        replies_result = await db.execute(
            select(ForumReply).where(
                (ForumReply.post_id == post_id) &
                (ForumReply.is_deleted == False)
            ).offset(skip).limit(limit)
        )
        replies = replies_result.scalars().all()
        
        return [ForumReplyResponse.from_orm(r) for r in replies]
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{forum_id}/posts/{post_id}/replies/{reply_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reply(
    forum_id: str,
    post_id: str,
    reply_id: str,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Delete reply (author or forum creator only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        reply_result = await db.execute(select(ForumReply).where(ForumReply.id == reply_id))
        reply = reply_result.scalar_one_or_none()
        if not reply:
            raise ForumReplyNotFound()
        
        if reply.author_id != user_id and forum.creator_id != user_id:
            raise UnauthorizedAccess("Only author or forum creator can delete reply")
        
        reply.is_deleted = True
        await db.commit()
        
        await trigger_webhook("forum.reply_deleted", {
            "forum_id": forum_id,
            "post_id": post_id,
            "reply_id": reply_id
        }, user_id)
        
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
