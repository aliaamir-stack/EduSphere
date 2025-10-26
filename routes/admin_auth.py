from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import uuid

from database import get_db
from models import Admin, RefreshToken
from schemas import AdminLoginRequest, AdminTokenResponse, AdminResponse, RefreshTokenRequest
from utils.jwt_handler import create_access_token, create_refresh_token, verify_token
from utils.password_handler import hash_password, verify_password
from utils.exceptions import (
    InvalidCredentialsException, AdminNotFoundException, InvalidTokenException
)
from utils.n8n_webhook import N8nWebhook
from config import settings

router = APIRouter(prefix="/api/auth/admin", tags=["Admin Auth"])

@router.post("/login", response_model=AdminTokenResponse)
async def admin_login(
    request: AdminLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """Admin login with email and password"""
    try:
        # Find admin
        result = await db.execute(
            select(Admin).where(Admin.email == request.email)
        )
        admin = result.scalar_one_or_none()
        
        if not admin:
            raise AdminNotFoundException("Admin not found")
        
        if not admin.is_active:
            raise InvalidCredentialsException("Admin account is inactive")
        
        # Verify password
        if not verify_password(request.password, admin.password_hash):
            raise InvalidCredentialsException("Invalid email or password")
        
        # Update last login
        admin.last_login = datetime.utcnow()
        await db.commit()
        
        # Create tokens
        access_token = create_access_token({
            "sub": str(admin.id),
            "email": admin.email,
            "role": "admin"
        })
        
        refresh_token = create_refresh_token({
            "sub": str(admin.id),
            "email": admin.email
        })
        
        # Store refresh token
        refresh_token_obj = RefreshToken(
            id=uuid.uuid4(),
            user_id=admin.id,
            token=refresh_token,
            expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        )
        
        db.add(refresh_token_obj)
        await db.commit()
        
        # Trigger n8n webhook
        await N8nWebhook.trigger_event("admin_login", {
            "admin_id": str(admin.id),
            "email": admin.email
        })
        
        return AdminTokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            admin=AdminResponse.from_orm(admin)
        )
    
    except (AdminNotFoundException, InvalidCredentialsException):
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@router.post("/refresh", response_model=AdminTokenResponse)
async def refresh_admin_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """Refresh admin access token"""
    try:
        # Verify refresh token
        payload = verify_token(request.refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise InvalidTokenException("Invalid refresh token")
        
        admin_id = payload.get("sub")
        
        # Check if refresh token exists and is not revoked
        result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.token == request.refresh_token,
                RefreshToken.user_id == admin_id
            )
        )
        refresh_token_obj = result.scalar_one_or_none()
        
        if not refresh_token_obj or refresh_token_obj.is_revoked:
            raise InvalidTokenException("Refresh token is invalid or revoked")
        
        if datetime.utcnow() > refresh_token_obj.expires_at:
            raise InvalidTokenException("Refresh token has expired")
        
        # Get admin
        result = await db.execute(
            select(Admin).where(Admin.id == admin_id)
        )
        admin = result.scalar_one_or_none()
        
        if not admin or not admin.is_active:
            raise AdminNotFoundException("Admin not found or inactive")
        
        # Create new access token
        new_access_token = create_access_token({
            "sub": str(admin.id),
            "email": admin.email,
            "role": "admin"
        })
        
        return AdminTokenResponse(
            access_token=new_access_token,
            refresh_token=request.refresh_token,
            admin=AdminResponse.from_orm(admin)
        )
    
    except (InvalidTokenException, AdminNotFoundException):
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Token refresh failed: {str(e)}"
        )
