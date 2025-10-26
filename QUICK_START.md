# Quick Start Guide - EduSphere Backend

Get all three services running in 5 minutes.

## Prerequisites
- Python 3.9+
- PostgreSQL (Supabase account)

## One-Command Setup

\`\`\`bash
# 1. Clone and setup
cd edusphere-auth
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# 2. Copy .env files
cp .env.example .env
cp forum_service/.env.example forum_service/.env
cp bot_service/.env.example bot_service/.env

# 3. Initialize databases
python scripts/init_auth_db.py
python forum_service/scripts/init_forum_db.py
python bot_service/scripts/init_bot_db.py

# 4. Create admin
python scripts/create_admin.py --email admin@edusphere.com --password SecurePassword123 --name "Admin"
\`\`\`

## Run Services (3 Terminals)

**Terminal 1:**
\`\`\`bash
uvicorn main:app --reload --port 8000
\`\`\`

**Terminal 2:**
\`\`\`bash
cd forum_service
uvicorn main:app --reload --port 8001
\`\`\`

**Terminal 3:**
\`\`\`bash
cd bot_service
uvicorn main:app --reload --port 8002
\`\`\`

## Test It

\`\`\`bash
# Signup
curl -X POST http://localhost:8000/api/student/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","name":"Test User"}'

# View API docs
open http://localhost:8000/docs
open http://localhost:8001/docs
open http://localhost:8002/docs
\`\`\`

Done! All services running.
