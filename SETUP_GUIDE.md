# EduSphere Backend Setup Guide

Complete setup instructions for all three backend services: Authentication, Forum, and Bot Service.

## Prerequisites

- Python 3.9+
- PostgreSQL (Supabase)
- pip (Python package manager)
- Git

## Project Structure

\`\`\`
edusphere-auth/
├── scripts/
│   ├── init_auth_db.py          # Initialize auth database
│   └── create_admin.py          # Create admin user
├── utils/
│   ├── jwt_handler.py
│   ├── email_service.py
│   ├── exceptions.py
│   └── password_handler.py
├── routes/
│   ├── student_auth.py
│   └── admin_auth.py
├── models.py
├── database.py
├── config.py
├── main.py
├── requirements.txt
├── .env
└── .env.example

forum_service/
├── scripts/
│   └── init_forum_db.py         # Initialize forum database
├── utils/
│   ├── jwt_handler.py
│   ├── exceptions.py
│   └── n8n_webhook.py
├── routes/
│   ├── forums.py
│   ├── members.py
│   └── posts.py
├── models.py
├── database.py
├── config.py
├── main.py
├── requirements.txt
├── .env
└── .env.example

bot_service/
├── scripts/
│   └── init_bot_db.py           # Initialize bot database
├── utils/
│   ├── jwt_handler.py
│   ├── gemini_service.py
│   ├── exceptions.py
│   └── n8n_webhook.py
├── routes/
│   └── chat.py
├── models.py
├── database.py
├── config.py
├── main.py
├── requirements.txt
├── .env
└── .env.example
\`\`\`

---

## Step 1: Clone & Setup Environment

\`\`\`bash
# Navigate to project directory
cd edusphere-auth

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
\`\`\`

---

## Step 2: Configure Environment Variables

### Root Directory (.env)

Copy `.env.example` to `.env` and update with your credentials:

\`\`\`bash
cp .env.example .env
\`\`\`

Edit `.env`:
\`\`\`
DATABASE_URL=postgresql://postgres:aliaamirkhan@db.jrqosrwmqcagzdjfxrje.supabase.co:5432/postgres
SECRET_KEY=your_super_secret_key_change_this_in_production
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
FRONTEND_URL=http://localhost:3000
\`\`\`

### Forum Service (.env)

\`\`\`bash
cd forum_service
cp .env.example .env
\`\`\`

Edit `forum_service/.env`:
\`\`\`
DATABASE_URL=postgresql+asyncpg://postgres:aliaamirkhan@db.jrqosrwmqcagzdjfxrje.supabase.co:5432/postgres
SECRET_KEY=your-secret-key-here-change-in-production
AUTH_SERVICE_URL=http://localhost:8000
\`\`\`

### Bot Service (.env)

\`\`\`bash
cd ../bot_service
cp .env.example .env
\`\`\`

Edit `bot_service/.env`:
\`\`\`
DATABASE_URL=postgresql+asyncpg://postgres:aliaamirkhan@db.jrqosrwmqcagzdjfxrje.supabase.co:5432/postgres
SECRET_KEY=your-secret-key-here-change-in-production
GOOGLE_API_KEY=AIzaSyBxaNLQt9AETJcJ9-r5cFvUXJdiFBgyuDA
\`\`\`

---

## Step 3: Initialize Databases

### Initialize Auth Database

\`\`\`bash
# From root directory
python scripts/init_auth_db.py
\`\`\`

Expected output:
\`\`\`
🔄 Initializing authentication database...
✅ Authentication database initialized successfully!
📝 Tables created: users, magic_links, refresh_tokens, admins
\`\`\`

### Initialize Forum Database

\`\`\`bash
# From root directory
python forum_service/scripts/init_forum_db.py
\`\`\`

Expected output:
\`\`\`
🔄 Initializing forum service database...
✅ Forum database initialized successfully!
📝 Tables created: forums, forum_posts, forum_replies, access_requests, users
\`\`\`

### Initialize Bot Database

\`\`\`bash
# From root directory
python bot_service/scripts/init_bot_db.py
\`\`\`

Expected output:
\`\`\`
🔄 Initializing bot service database...
✅ Bot database initialized successfully!
📝 Tables created: bot_conversations, bot_messages, bot_feedback
\`\`\`

---

## Step 4: Create Admin User

\`\`\`bash
# From root directory
python scripts/create_admin.py --email admin@edusphere.com --password SecurePassword123 --name "Admin User"
\`\`\`

Expected output:
\`\`\`
Admin created successfully!
Email: admin@edusphere.com
Full Name: Admin User
ID: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
\`\`\`

---

## Step 5: Run All Services

Open 3 separate terminal windows and run each service:

### Terminal 1: Authentication Service (Port 8000)

\`\`\`bash
# From root directory
uvicorn main:app --reload --port 8000
\`\`\`

Output:
\`\`\`
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
\`\`\`

### Terminal 2: Forum Service (Port 8001)

\`\`\`bash
# From root directory
cd forum_service
uvicorn main:app --reload --port 8001
\`\`\`

Output:
\`\`\`
INFO:     Uvicorn running on http://127.0.0.1:8001
INFO:     Application startup complete
\`\`\`

### Terminal 3: Bot Service (Port 8002)

\`\`\`bash
# From root directory
cd bot_service
uvicorn main:app --reload --port 8002
\`\`\`

Output:
\`\`\`
INFO:     Uvicorn running on http://127.0.0.1:8002
INFO:     Application startup complete
\`\`\`

---

## Step 6: Verify Services Are Running

### Check Auth Service
\`\`\`bash
curl http://localhost:8000/docs
\`\`\`

### Check Forum Service
\`\`\`bash
curl http://localhost:8001/docs
\`\`\`

### Check Bot Service
\`\`\`bash
curl http://localhost:8002/docs
\`\`\`

All should return Swagger UI documentation.

---

## Testing Workflow

### 1. Student Signup (Auth Service)

\`\`\`bash
curl -X POST http://localhost:8000/api/student/signup \
  -H "Content-Type: application/json" \
  -d '{
    "email": "student@example.com",
    "name": "John Doe"
  }'
\`\`\`

Check email for magic link token.

### 2. Verify Magic Link

\`\`\`bash
curl -X POST http://localhost:8000/api/student/verify-magic-link \
  -H "Content-Type: application/json" \
  -d '{
    "token": "token_from_email"
  }'
\`\`\`

Save the `access_token` returned.

### 3. Create Forum (Forum Service)

\`\`\`bash
curl -X POST http://localhost:8001/api/forums \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Python Basics",
    "description": "Learn Python fundamentals",
    "is_private": false
  }'
\`\`\`

### 4. Chat with Bot (Bot Service)

\`\`\`bash
curl -X POST http://localhost:8002/api/chat/message \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "How do I learn Python?",
    "conversation_id": null
  }'
\`\`\`

---

## Troubleshooting

### Database Connection Error

**Error**: `could not translate host name "db.jrqosrwmqcagzdjfxrje.supabase.co" to address`

**Solution**: 
- Check internet connection
- Verify DATABASE_URL in .env is correct
- Ensure Supabase project is active

### Port Already in Use

**Error**: `Address already in use`

**Solution**:
\`\`\`bash
# Kill process on port 8000
# Windows:
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# macOS/Linux:
lsof -ti:8000 | xargs kill -9
\`\`\`

### Module Not Found

**Error**: `ModuleNotFoundError: No module named 'sqlalchemy'`

**Solution**:
\`\`\`bash
# Ensure virtual environment is activated
pip install -r requirements.txt
\`\`\`

### Magic Link Not Received

**Error**: Email not arriving

**Solution**:
- Check SMTP credentials in .env
- Verify Gmail app password (not regular password)
- Check spam folder
- Enable "Less secure app access" if using Gmail

### JWT Token Invalid

**Error**: `Invalid token` or `Token expired`

**Solution**:
- Ensure SECRET_KEY is same across all services
- Check token hasn't expired (default 30 minutes)
- Use refresh token to get new access token

---

## Environment Variables Reference

### Auth Service (.env)

| Variable | Description | Example |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | postgresql://user:pass@host/db |
| SECRET_KEY | JWT signing key | your-secret-key |
| SMTP_USER | Gmail address | your-email@gmail.com |
| SMTP_PASSWORD | Gmail app password | xxxx xxxx xxxx xxxx |
| FRONTEND_URL | Frontend URL for magic links | http://localhost:3000 |

### Forum Service (.env)

| Variable | Description | Example |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL async connection | postgresql+asyncpg://user:pass@host/db |
| SECRET_KEY | JWT signing key | your-secret-key |
| AUTH_SERVICE_URL | Auth service URL | http://localhost:8000 |

### Bot Service (.env)

| Variable | Description | Example |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL async connection | postgresql+asyncpg://user:pass@host/db |
| SECRET_KEY | JWT signing key | your-secret-key |
| GOOGLE_API_KEY | Google Gemini API key | AIzaSy... |

---

## API Documentation

Once services are running, access interactive Swagger documentation:

- **Auth Service**: http://localhost:8000/docs
- **Forum Service**: http://localhost:8001/docs
- **Bot Service**: http://localhost:8002/docs

---

## Deployment

### Deploy to Vercel

\`\`\`bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel
\`\`\`

### Deploy to Railway

\`\`\`bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Deploy
railway up
\`\`\`

### Deploy to Heroku

\`\`\`bash
# Install Heroku CLI
# Then:
heroku login
heroku create your-app-name
git push heroku main
\`\`\`

---

## Support

For issues or questions:
1. Check the Troubleshooting section
2. Review API documentation at `/docs` endpoints
3. Check service logs in terminal
4. Verify all environment variables are set correctly

---

## Next Steps

1. Connect frontend to these APIs
2. Setup n8n webhooks for automation
3. Configure email templates
4. Setup monitoring and logging
5. Deploy to production

Happy coding!
