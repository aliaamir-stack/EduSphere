from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid

from database import get_db
from models import Admin, User
from schemas import AdminResponse
from utils.password_handler import hash_password
from utils.jwt_handler import verify_token
from utils.exceptions import AccessDeniedException, AdminNotFoundException, UserAlreadyExistsException
from utils.n8n_webhook import N8nWebhook
from fastapi import Header

router = APIRouter(prefix="/api/admin", tags=["Admin Management"])

async def verify_admin_token(authorization: str = Header(None)) -> str:
    """Verify admin token from Authorization header"""
    if not authorization or not authorization.startswith("Bearer "):
        raise AccessDeniedException("Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    payload = verify_token(token)
    
    if not payload or payload.get("role") != "admin":
        raise AccessDeniedException("Admin access required")
    
    return payload.get("sub")

@router.post("/create-admin", response_model=AdminResponse)
async def create_admin(
    email: str,
    password: str,
    full_name: str,
    db: AsyncSession = Depends(get_db),
    admin_id: str = Depends(verify_admin_token)
):
    """Create new admin (admin only)"""
    try:
        # Check if admin already exists
        result = await db.execute(
            select(Admin).where(Admin.email == email)
        )
        existing_admin = result.scalar_one_or_none()
        
        if existing_admin:
            raise UserAlreadyExistsException(f"Admin with email {email} already exists")
        
        # Create new admin
        new_admin = Admin(
            id=uuid.uuid4(),
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            is_active=True
        )
        
        db.add(new_admin)
        await db.commit()
        
        # Trigger n8n webhook
        await N8nWebhook.trigger_event("admin_created", {
            "admin_id": str(new_admin.id),
            "email": email,
            "created_by": admin_id
        })
        
        return AdminResponse.from_orm(new_admin)
    
    except UserAlreadyExistsException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create admin: {str(e)}"
        )

@router.get("/users", response_model=List[dict])
async def get_all_users(
    db: AsyncSession = Depends(get_db),
    admin_id: str = Depends(verify_admin_token)
):
    """Get all users (admin only)"""
    try:
        result = await db.execute(select(User))
        users = result.scalars().all()
        
        return [
            {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role.value,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "created_at": user.created_at,
                "last_login": user.last_login
            }
            for user in users
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch users: {str(e)}"
        )

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin_id: str = Depends(verify_admin_token)
):
    """Delete user (admin only)"""
    try:
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        await db.delete(user)
        await db.commit()
        
        # Trigger n8n webhook
        await N8nWebhook.trigger_event("user_deleted", {
            "user_id": user_id,
            "deleted_by": admin_id
        })
        
        return {"message": f"User {user_id} deleted successfully"}
    
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete user: {str(e)}"
        )

@router.put("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin_id: str = Depends(verify_admin_token)
):
    """Deactivate user (admin only)"""
    try:
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        user.is_active = False
        await db.commit()
        
        # Trigger n8n webhook
        await N8nWebhook.trigger_event("user_deactivated", {
            "user_id": user_id,
            "deactivated_by": admin_id
        })
        
        return {"message": f"User {user_id} deactivated successfully"}
    
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deactivate user: {str(e)}"
        )
