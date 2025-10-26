from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import Forum, User, forum_members, AccessRequest, AccessRequestStatusEnum, ForumPrivacyEnum
from utils.exceptions import ForumNotFound, UnauthorizedAccess, AlreadyMember, NotMember, PrivateForumAccess, UserNotFound
from utils.jwt_handler import get_user_from_token
from utils.n8n_webhook import trigger_webhook
from schemas import AccessRequestResponse, AccessRequestCreate, AccessRequestApprove
import uuid
from typing import List

router = APIRouter(prefix="/forums", tags=["members"])

async def get_current_user(authorization: str = None) -> str:
    """Extract user from authorization header"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    token = authorization.split(" ")[1]
    return get_user_from_token(token)

@router.post("/{forum_id}/join", status_code=status.HTTP_200_OK)
async def join_forum(
    forum_id: str,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Join a public forum"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        # Check if private
        if forum.privacy == ForumPrivacyEnum.PRIVATE:
            raise PrivateForumAccess()
        
        # Check if already member
        is_member = any(member.id == user_id for member in forum.members)
        if is_member:
            raise AlreadyMember()
        
        # Add member
        stmt = forum_members.insert().values(forum_id=forum_id, user_id=user_id)
        await db.execute(stmt)
        await db.commit()
        
        await trigger_webhook("forum.member_joined", {
            "forum_id": forum_id,
            "user_id": user_id
        }, user_id)
        
        return {"message": "Successfully joined forum"}
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/{forum_id}/request-access", response_model=AccessRequestResponse, status_code=status.HTTP_201_CREATED)
async def request_access(
    forum_id: str,
    request_data: AccessRequestCreate,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Request access to private forum"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        # Check if already member
        is_member = any(member.id == user_id for member in forum.members)
        if is_member:
            raise AlreadyMember()
        
        # Check for existing pending request
        existing = await db.execute(
            select(AccessRequest).where(
                (AccessRequest.forum_id == forum_id) &
                (AccessRequest.user_id == user_id) &
                (AccessRequest.status == AccessRequestStatusEnum.PENDING)
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Access request already pending")
        
        request_id = str(uuid.uuid4())
        access_request = AccessRequest(
            id=request_id,
            forum_id=forum_id,
            user_id=user_id,
            message=request_data.message
        )
        
        db.add(access_request)
        await db.commit()
        await db.refresh(access_request)
        
        await trigger_webhook("forum.access_requested", {
            "forum_id": forum_id,
            "user_id": user_id,
            "message": request_data.message
        }, user_id)
        
        return AccessRequestResponse.from_orm(access_request)
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{forum_id}/access-requests", response_model=List[AccessRequestResponse])
async def get_access_requests(
    forum_id: str,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Get pending access requests (forum creator only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        if forum.creator_id != user_id:
            raise UnauthorizedAccess("Only forum creator can view access requests")
        
        requests_result = await db.execute(
            select(AccessRequest).where(
                (AccessRequest.forum_id == forum_id) &
                (AccessRequest.status == AccessRequestStatusEnum.PENDING)
            )
        )
        requests = requests_result.scalars().all()
        
        return [AccessRequestResponse.from_orm(r) for r in requests]
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/{forum_id}/access-requests/{request_id}/approve", status_code=status.HTTP_200_OK)
async def approve_access_request(
    forum_id: str,
    request_id: str,
    approval_data: AccessRequestApprove,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Approve or reject access request (forum creator only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        if forum.creator_id != user_id:
            raise UnauthorizedAccess("Only forum creator can approve requests")
        
        request_result = await db.execute(
            select(AccessRequest).where(AccessRequest.id == request_id)
        )
        access_request = request_result.scalar_one_or_none()
        if not access_request:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Access request not found")
        
        if approval_data.approved:
            access_request.status = AccessRequestStatusEnum.APPROVED
            access_request.reviewed_by = user_id
            
            # Add user as member
            stmt = forum_members.insert().values(forum_id=forum_id, user_id=access_request.user_id)
            await db.execute(stmt)
            
            await trigger_webhook("forum.access_approved", {
                "forum_id": forum_id,
                "user_id": access_request.user_id
            }, user_id)
        else:
            access_request.status = AccessRequestStatusEnum.REJECTED
            access_request.reviewed_by = user_id
            
            await trigger_webhook("forum.access_rejected", {
                "forum_id": forum_id,
                "user_id": access_request.user_id
            }, user_id)
        
        await db.commit()
        
        return {"message": "Access request processed"}
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.delete("/{forum_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    forum_id: str,
    member_id: str,
    authorization: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Remove member from forum (creator only)"""
    try:
        user_id = await get_current_user(authorization)
        
        result = await db.execute(select(Forum).where(Forum.id == forum_id))
        forum = result.scalar_one_or_none()
        if not forum:
            raise ForumNotFound()
        
        if forum.creator_id != user_id:
            raise UnauthorizedAccess("Only forum creator can remove members")
        
        # Check if member exists
        is_member = any(member.id == member_id for member in forum.members)
        if not is_member:
            raise NotMember()
        
        # Remove member
        stmt = forum_members.delete().where(
            (forum_members.c.forum_id == forum_id) &
            (forum_members.c.user_id == member_id)
        )
        await db.execute(stmt)
        await db.commit()
        
        await trigger_webhook("forum.member_removed", {
            "forum_id": forum_id,
            "member_id": member_id
        }, user_id)
        
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
