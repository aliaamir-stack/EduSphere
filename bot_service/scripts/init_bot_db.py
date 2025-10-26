"""
Initialize bot service database tables
Run this script once to set up the bot database schema
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import init_db, engine

async def main():
    try:
        print("🔄 Initializing bot service database...")
        await init_db()
        print("✅ Bot database initialized successfully!")
        print("📝 Tables created: bot_conversations, bot_messages, bot_feedback")
    except Exception as e:
        print(f"❌ Error initializing bot database: {str(e)}")
        sys.exit(1)
    finally:
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
