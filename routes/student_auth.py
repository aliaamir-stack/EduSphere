from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import secrets
import uuid

from database import get_db
from models import User, MagicLink, RefreshToken, UserRole
from schemas import (
    StudentSignupRequest, StudentLoginRequest, MagicLinkVerifyRequest,
    TokenResponse, UserResponse, RefreshTokenRequest
)
from utils.email_service import EmailService
from utils.jwt_handler import create_access_token, create_refresh_token, verify_token
from utils.exceptions import (
    UserAlreadyExistsException, UserNotFoundException, MagicLinkExpiredException,
    MagicLinkAlreadyUsedException, InvalidTokenException, AuthenticationException
)
from utils.n8n_webhook import N8nWebhook
from config import settings

router = APIRouter(prefix="/api/auth/student", tags=["Student Auth"])

@router.post("/signup", response_model=dict)
async def student_signup(
    request: StudentSignupRequest,
    db: AsyncSession = Depends(get_db)
):
    """Student signup with magic link"""
    try:
        # Check if user already exists
        result = await db.execute(
            select(User).where(User.email == request.email)
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise UserAlreadyExistsException(f"User with email {request.email} already exists")
        
        # Create new user
        new_user = User(
            id=uuid.uuid4(),
            email=request.email,
            full_name=request.full_name,
            role=UserRole.STUDENT,
            is_active=True,
            is_verified=False
        )
        
        db.add(new_user)
        await db.commit()
        
        # Generate magic link
        token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(minutes=settings.MAGIC_LINK_EXPIRE_MINUTES)
        
        magic_link = MagicLink(
            id=uuid.uuid4(),
            email=request.email,
            token=token,
            expires_at=expires_at
        )
        
        db.add(magic_link)
        await db.commit()
        
        # Send magic link email
        await EmailService.send_magic_link(request.email, token, request.full_name)
        
        # Trigger n8n webhook
        await N8nWebhook.trigger_event("student_signup", {
            "user_id": str(new_user.id),
            "email": request.email,
            "full_name": request.full_name
        })
        
        return {
            "message": "Signup successful. Check your email for the magic link.",
            "email": request.email
        }
    
    except UserAlreadyExistsException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Signup failed: {str(e)}"
        )

@router.post("/login", response_model=dict)
async def student_login(
    request: StudentLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """Student login with magic link"""
    try:
        # Check if user exists
        result = await db.execute(
            select(User).where(User.email == request.email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise UserNotFoundException(f"User with email {request.email} not found")
        
        if not user.is_active:
            raise AuthenticationException("User account is inactive")
        
        # Generate magic link
        token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(minutes=settings.MAGIC_LINK_EXPIRE_MINUTES)
        
        magic_link = MagicLink(
            id=uuid.uuid4(),
            email=request.email,
            token=token,
            expires_at=expires_at
        )
        
        db.add(magic_link)
        await db.commit()
        
        # Send magic link email
        await EmailService.send_magic_link(request.email, token, user.full_name)
        
        # Trigger n8n webhook
        await N8nWebhook.trigger_event("student_login_requested", {
            "user_id": str(user.id),
            "email": request.email
        })
        
        return {
            "message": "Magic link sent to your email",
            "email": request.email
        }
    
    except (UserNotFoundException, AuthenticationException):
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@router.post("/verify-magic-link", response_model=TokenResponse)
async def verify_magic_link(
    request: MagicLinkVerifyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Verify magic link and return tokens"""
    try:
        # Find magic link
        result = await db.execute(
            select(MagicLink).where(MagicLink.token == request.token)
        )
        magic_link = result.scalar_one_or_none()
        
        if not magic_link:
            raise InvalidTokenException("Invalid magic link")
        
        if magic_link.is_used:
            raise MagicLinkAlreadyUsedException("This magic link has already been used")
        
        if datetime.utcnow() > magic_link.expires_at:
            raise MagicLinkExpiredException("Magic link has expired")
        
        # Find user
        result = await db.execute(
            select(User).where(User.email == magic_link.email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise UserNotFoundException("User not found")
        
        # Mark magic link as used
        magic_link.is_used = True
        user.is_verified = True
        user.last_login = datetime.utcnow()
        
        await db.commit()
        
        # Create tokens
        access_token = create_access_token({
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value
        })
        
        refresh_token = create_refresh_token({
            "sub": str(user.id),
            "email": user.email
        })
        
        # Store refresh token
        refresh_token_obj = RefreshToken(
            id=uuid.uuid4(),
            user_id=user.id,
            token=refresh_token,
            expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        )
        
        db.add(refresh_token_obj)
        await db.commit()
        
        # Trigger n8n webhook
        await N8nWebhook.trigger_event("student_verified", {
            "user_id": str(user.id),
            "email": user.email
        })
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.from_orm(user)
        )
    
    except (InvalidTokenException, MagicLinkAlreadyUsedException, MagicLinkExpiredException, UserNotFoundException):
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Verification failed: {str(e)}"
        )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_access_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token using refresh token"""
    try:
        # Verify refresh token
        payload = verify_token(request.refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise InvalidTokenException("Invalid refresh token")
        
        user_id = payload.get("sub")
        
        # Check if refresh token exists and is not revoked
        result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.token == request.refresh_token,
                RefreshToken.user_id == user_id
            )
        )
        refresh_token_obj = result.scalar_one_or_none()
        
        if not refresh_token_obj or refresh_token_obj.is_revoked:
            raise InvalidTokenException("Refresh token is invalid or revoked")
        
        if datetime.utcnow() > refresh_token_obj.expires_at:
            raise InvalidTokenException("Refresh token has expired")
        
        # Get user
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise UserNotFoundException("User not found or inactive")
        
        # Create new access token
        new_access_token = create_access_token({
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value
        })
        
        return TokenResponse(
            access_token=new_access_token,
            refresh_token=request.refresh_token,
            user=UserResponse.from_orm(user)
        )
    
    except (InvalidTokenException, UserNotFoundException):
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Token refresh failed: {str(e)}"
        )
