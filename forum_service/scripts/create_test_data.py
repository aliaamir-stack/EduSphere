import asyncio
from database import AsyncSessionLocal, init_db
from models import User, Forum, ForumPost
import uuid
from datetime import datetime

async def create_test_data():
    """Create test data for forum service"""
    await init_db()
    
    async with AsyncSessionLocal() as session:
        # Create test users
        student1 = User(
            id=str(uuid.uuid4()),
            email="student1@edusphere.com",
            name="Student One",
            role="student",
            is_active=True
        )
        student2 = User(
            id=str(uuid.uuid4()),
            email="student2@edusphere.com",
            name="Student Two",
            role="student",
            is_active=True
        )
        
        session.add(student1)
        session.add(student2)
        await session.commit()
        
        print(f"Created test users: {student1.id}, {student2.id}")

if __name__ == "__main__":
    asyncio.run(create_test_data())
