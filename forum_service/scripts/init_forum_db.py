"""
Initialize forum service database tables
Run this script once to set up the forum database schema
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import init_db, engine

async def main():
    try:
        print("🔄 Initializing forum service database...")
        await init_db()
        print("✅ Forum database initialized successfully!")
        print("📝 Tables created: forums, forum_posts, forum_replies, access_requests, users")
    except Exception as e:
        print(f"❌ Error initializing forum database: {str(e)}")
        sys.exit(1)
    finally:
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
