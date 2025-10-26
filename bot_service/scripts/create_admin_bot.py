"""
Script to initialize bot service with admin settings
"""
import asyncio
from database import init_db

async def main():
    print("Initializing EduSphere Bot Service...")
    await init_db()
    print("✓ Database tables created successfully")
    print("✓ Bot service is ready to use")
    print("\nNext steps:")
    print("1. Configure .env file with your credentials")
    print("2. Run: uvicorn main:app --reload --port 8002")
    print("3. Access API docs at: http://localhost:8002/docs")

if __name__ == "__main__":
    asyncio.run(main())
