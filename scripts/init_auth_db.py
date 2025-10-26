"""
Initialize authentication database tables
Run this script once to set up the database schema
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import init_db, engine

async def main():
    try:
        print("🔄 Initializing authentication database...")
        await init_db()
        print("✅ Authentication database initialized successfully!")
        print("📝 Tables created: users, magic_links, refresh_tokens, admins")
    except Exception as e:
        print(f"❌ Error initializing database: {str(e)}")
        sys.exit(1)
    finally:
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
