from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from database import get_db
from models import Forum, ForumPost, ForumReply, AccessRequest, User, forum_members, ForumPrivacyEnum, AccessRequestStatusEnum
from schemas import ForumCreate, ForumUpdate, ForumResponse, ForumDetailResponse
from utils.exceptions import ForumNotFound, UnauthorizedAccess, AlreadyMember, NotMember, PrivateForumAccess, UserNotFound
from utils.jwt_handler import get_user_from_token
from utils.n8n_webhook import trigger_webhook
import uuid
from typing import List

router = APIRouter(prefix="/forums", tags=["forums"])

async def get_current_user(authorization: str = None) -> str:
    """Extract user from authorization header"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    token = authorization.split(" ")[1]
    return get_user_from_token(token)

@router.post("", response_model=ForumResponse, status_code=status.HTTP_201_CREATED)
async def create_forum(
    forum_data: ForumCreate,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Create a new forum (any student can create)"""
    try:
        user_id = await get_current_user(authorization)
        
        # Verify user exists and is a student
        user_result = await db.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if not user:
            raise UserNotFound()
        
        forum_id = str(uuid.uuid4())
        new_forum = Forum(
            id=forum_id,
            name=forum_data.name,
            description=forum_data.description,
            creator_id=user_id,
            privacy=forum_data.privacy
        )
        
        db.add(new_forum)
        
        # Add creator as member
        stmt = forum_members.insert().values(forum_id=forum_id, user_id=user_id)
        await db.execute(stmt)
        
        await db.commit()
        await db.refresh(new_forum)
        
        # Trigger webhook
        await trigger_webhook("forum.created", {
            "forum_id": forum_id,
            "name": forum_data.name,
            "privacy": forum_data.privacy
        }, user_id)
        
        return ForumResponse(
            id=new_forum.id,
            name=new_forum.name,
            description=new_forum.description,
            creator_id=new_forum.creator_id,
            privacy=new_forum.privacy,
            created_at=new_forum.created_at,
            updated_at=new_forum.updated_at,
            is_active=new_forum.is_active,
            member_count=1
        )
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("", response_model=List[ForumResponse])
async def list_forums(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """List all public forums and private forums user is member of"""
    try:
        user_id = await get_current_user(authorization)
        
        # Get public forums and private forums user is member of
        stmt = select(Forum).where(
            (Forum.privacy == ForumPrivacyEnum.PUBLIC) |
            (Forum.members.any(User.id == user_id))
        ).offset(skip).limit(limit)
        
        result = await db.execute(stmt)
        forums = result.scalars().all()
        
        response = []
        for forum in forums:
            member_count = len(forum.members)
            response.append(ForumResponse(
                id=forum.id,
                name=forum.name,
                description=forum.description,
                creator_id=forum.creator_id,
                privacy=forum.privacy,
                created_at=forum.created_at,
                updated_at=forum.updated_at,
                is_active=forum.is_active,
                member_count=member_count
            ))
        
        return response
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{forum_id}", response_model=ForumDetailResponse)
async def get_forum(
    forum_id: str,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Get forum details"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        # Check access
        is_member = any(member.id == user_id for member in forum.members)
        if forum.privacy == ForumPrivacyEnum.PRIVATE and not is_member and forum.creator_id != user_id:
            raise PrivateForumAccess()
        
        member_ids = [member.id for member in forum.members]
        post_count = len([p for p in forum.posts if not p.is_deleted])
        
        return ForumDetailResponse(
            id=forum.id,
            name=forum.name,
            description=forum.description,
            creator_id=forum.creator_id,
            privacy=forum.privacy,
            created_at=forum.created_at,
            updated_at=forum.updated_at,
            is_active=forum.is_active,
            members=member_ids,
            member_count=len(forum.members),
            post_count=post_count
        )
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.put("/{forum_id}", response_model=ForumResponse)
async def update_forum(
    forum_id: str,
    forum_data: ForumUpdate,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Update forum (creator only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        if forum.creator_id != user_id:
            raise UnauthorizedAccess("Only forum creator can update")
        
        if forum_data.name:
            forum.name = forum_data.name
        if forum_data.description is not None:
            forum.description = forum_data.description
        if forum_data.privacy:
            forum.privacy = forum_data.privacy
        
        await db.commit()
        await db.refresh(forum)
        
        await trigger_webhook("forum.updated", {
            "forum_id": forum_id,
            "name": forum.name
        }, user_id)
        
        return ForumResponse(
            id=forum.id,
            name=forum.name,
            description=forum.description,
            creator_id=forum.creator_id,
            privacy=forum.privacy,
            created_at=forum.created_at,
            updated_at=forum.updated_at,
            is_active=forum.is_active,
            member_count=len(forum.members)
        )
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{forum_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_forum(
    forum_id: str,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Delete forum (creator only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        if forum.creator_id != user_id:
            raise UnauthorizedAccess("Only forum creator can delete")
        
        await db.delete(forum)
        await db.commit()
        
        await trigger_webhook("forum.deleted", {
            "forum_id": forum_id,
            "name": forum.name
        }, user_id)
        
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
