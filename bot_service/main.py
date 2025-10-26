from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from database import init_db
from routes import chat, feedback
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initializing database...")
    await init_db()
    logger.info("Bot service started successfully")
    yield
    # Shutdown
    logger.info("Bot service shutting down...")

app = FastAPI(
    title="EduSphere Bot Service",
    description="AI-powered tutoring and study assistance bot",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(feedback.router)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "bot_service"}

@app.get("/")
async def root():
    return {
        "service": "EduSphere Bot Service",
        "version": "1.0.0",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
