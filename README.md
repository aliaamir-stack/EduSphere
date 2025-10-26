# EduSphere Authentication & User Management Service

A production-ready FastAPI authentication service with magic link authentication, JWT tokens, and role-based access control.

## Features

- **Student Authentication**: Signup and login with magic links
- **Admin Authentication**: Email/password login (no signup)
- **Role-Based Access Control**: Student and Admin roles
- **JWT Tokens**: Access and refresh token management
- **Magic Links**: Secure email-based authentication
- **n8n Integration**: Webhook support for workflow automation
- **Exception Handling**: Comprehensive error handling
- **Async/Await**: Full async support with SQLAlchemy

## Setup

### 1. Install Dependencies
\`\`\`bash
pip install -r requirements.txt
\`\`\`

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and update:
\`\`\`bash
cp .env.example .env
\`\`\`

Key configurations:
- `DATABASE_URL`: Your Supabase PostgreSQL connection string
- `SECRET_KEY`: Generate a secure key for JWT
- `SMTP_*`: Email service credentials
- `N8N_WEBHOOK_URL`: Your n8n webhook URL (optional)

### 3. Initialize Database
\`\`\`bash
python -c "import asyncio; from database import init_db; asyncio.run(init_db())"
\`\`\`

### 4. Create Admin User
\`\`\`bash
python scripts/create_admin.py --email admin@edusphere.com --password secure_password --name "Admin User"
\`\`\`

### 5. Run the Server
\`\`\`bash
uvicorn main:app --reload
\`\`\`

Server will be available at `http://localhost:8000`

## API Endpoints

### Student Authentication

**Signup**
\`\`\`
POST /api/auth/student/signup
Content-Type: application/json

{
  "email": "student@example.com",
  "full_name": "John Doe"
}
\`\`\`

**Login**
\`\`\`
POST /api/auth/student/login
Content-Type: application/json

{
  "email": "student@example.com"
}
\`\`\`

**Verify Magic Link**
\`\`\`
POST /api/auth/student/verify-magic-link
Content-Type: application/json

{
  "token": "magic_link_token_from_email"
}
\`\`\`

**Refresh Token**
\`\`\`
POST /api/auth/student/refresh
Content-Type: application/json

{
  "refresh_token": "your_refresh_token"
}
\`\`\`

### Admin Authentication

**Login**
\`\`\`
POST /api/auth/admin/login
Content-Type: application/json

{
  "email": "admin@edusphere.com",
  "password": "secure_password"
}
\`\`\`

**Refresh Token**
\`\`\`
POST /api/auth/admin/refresh
Content-Type: application/json

{
  "refresh_token": "your_refresh_token"
}
\`\`\`

### Admin Management

**Create Admin** (Admin only)
\`\`\`
POST /api/admin/create-admin
Authorization: Bearer {admin_access_token}

{
  "email": "newadmin@edusphere.com",
  "password": "secure_password",
  "full_name": "New Admin"
}
\`\`\`

**Get All Users** (Admin only)
\`\`\`
GET /api/admin/users
Authorization: Bearer {admin_access_token}
\`\`\`

**Delete User** (Admin only)
\`\`\`
DELETE /api/admin/users/{user_id}
Authorization: Bearer {admin_access_token}
\`\`\`

**Deactivate User** (Admin only)
\`\`\`
PUT /api/admin/users/{user_id}/deactivate
Authorization: Bearer {admin_access_token}
\`\`\`

## n8n Integration

The service triggers webhooks for the following events:
- `student_signup`: When a student signs up
- `student_login_requested`: When a student requests login
- `student_verified`: When a student verifies their magic link
- `admin_login`: When an admin logs in
- `admin_created`: When a new admin is created
- `user_deleted`: When a user is deleted
- `user_deactivated`: When a user is deactivated

Configure your n8n webhook URL in `.env`:
\`\`\`
N8N_WEBHOOK_URL=http://your-n8n-instance/webhook/edusphere
\`\`\`

## Error Handling

All endpoints return appropriate HTTP status codes:
- `200`: Success
- `400`: Bad request / Validation error
- `401`: Unauthorized / Invalid credentials
- `403`: Forbidden / Access denied
- `404`: Not found
- `409`: Conflict / Resource already exists
- `500`: Internal server error

## Security Considerations

1. **Never commit `.env` file** - Use `.env.example` as template
2. **Use strong SECRET_KEY** - Generate with: `openssl rand -hex 32`
3. **Enable HTTPS** - Always use HTTPS in production
4. **SMTP Security** - Use app-specific passwords for email services
5. **Token Expiration** - Adjust token expiration times as needed
6. **CORS** - Configure CORS origins for production

## Database Schema

### Users Table
- `id`: UUID primary key
- `email`: Unique email address
- `full_name`: User's full name
- `role`: ENUM (student, admin)
- `is_active`: Boolean flag
- `is_verified`: Boolean flag
- `created_at`: Timestamp
- `updated_at`: Timestamp
- `last_login`: Timestamp

### Magic Links Table
- `id`: UUID primary key
- `email`: Email address
- `token`: Unique token
- `is_used`: Boolean flag
- `created_at`: Timestamp
- `expires_at`: Timestamp

### Refresh Tokens Table
- `id`: UUID primary key
- `user_id`: Foreign key to users
- `token`: Unique token
- `is_revoked`: Boolean flag
- `created_at`: Timestamp
- `expires_at`: Timestamp

### Admins Table
- `id`: UUID primary key
- `email`: Unique email address
- `password_hash`: Hashed password
- `full_name`: Admin's full name
- `is_active`: Boolean flag
- `created_at`: Timestamp
- `updated_at`: Timestamp
- `last_login`: Timestamp

## License

MIT
