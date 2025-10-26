import asyncio
import argparse
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select
import uuid
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Admin, Base
from utils.password_handler import hash_password
from config import settings

async def create_admin(email: str, password: str, full_name: str):
    """Create a new admin user"""
    
    # Create async engine
    DATABASE_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(DATABASE_URL, echo=False)
    
    AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with AsyncSessionLocal() as session:
        try:
            # Check if admin already exists
            result = await session.execute(
                select(Admin).where(Admin.email == email)
            )
            existing_admin = result.scalar_one_or_none()
            
            if existing_admin:
                print(f"Admin with email {email} already exists")
                return False
            
            # Create new admin
            new_admin = Admin(
                id=uuid.uuid4(),
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                is_active=True
            )
            
            session.add(new_admin)
            await session.commit()
            
            print(f"Admin created successfully!")
            print(f"Email: {email}")
            print(f"Full Name: {full_name}")
            print(f"ID: {new_admin.id}")
            
            return True
        
        except Exception as e:
            await session.rollback()
            print(f"Error creating admin: {str(e)}")
            return False
        
        finally:
            await engine.dispose()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a new admin user")
    parser.add_argument("--email", required=True, help="Admin email")
    parser.add_argument("--password", required=True, help="Admin password")
    parser.add_argument("--name", required=True, help="Admin full name")
    
    args = parser.parse_args()
    
    success = asyncio.run(create_admin(args.email, args.password, args.name))
    sys.exit(0 if success else 1)
