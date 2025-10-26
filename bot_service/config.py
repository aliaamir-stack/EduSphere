import os
from dotenv import load_dotenv

load_dotenv()

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost/edusphere")

# JWT
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Google Gemini API
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "AIzaSyBxaNLQt9AETJcJ9-r5cFvUXJdiFBgyuDA")

# n8n Webhook
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook/edusphere-bot")

# Bot Configuration
BOT_NAME = "EduSphere Tutor"
BOT_SYSTEM_PROMPT = """You are EduSphere Tutor, an AI assistant designed to help students with:
1. Academic tutoring and explanations
2. Study strategies and motivation
3. Homework help and problem-solving
4. Career guidance and learning paths
5. Exam preparation

Be encouraging, patient, and adaptive to the student's learning level. 
Always provide clear explanations with examples when possible.
If a question is outside your scope, politely redirect to appropriate resources."""

# Service Configuration
SERVICE_NAME = "bot_service"
SERVICE_PORT = 8002
