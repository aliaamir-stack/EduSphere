import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import settings
import logging

logger = logging.getLogger(__name__)

class EmailService:
    @staticmethod
    async def send_magic_link(email: str, token: str, full_name: Optional[str] = None):
        try:
            magic_link = f"{settings.FRONTEND_URL}/auth/verify?token={token}"
            
            subject = f"Your {settings.APP_NAME} Magic Link"
            
            html_content = f"""
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                        <h2>Welcome to {settings.APP_NAME}</h2>
                        <p>Hi {full_name or 'there'},</p>
                        <p>Click the link below to sign in to your account:</p>
                        <p style="margin: 30px 0;">
                            <a href="{magic_link}" style="background-color: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                                Sign In
                            </a>
                        </p>
                        <p>Or copy this link: <code>{magic_link}</code></p>
                        <p style="color: #666; font-size: 12px;">This link expires in {settings.MAGIC_LINK_EXPIRE_MINUTES} minutes.</p>
                        <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                        <p style="color: #999; font-size: 12px;">If you didn't request this link, please ignore this email.</p>
                    </div>
                </body>
            </html>
            """
            
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = settings.SMTP_FROM_EMAIL
            message["To"] = email
            
            message.attach(MIMEText(html_content, "html"))
            
            async with aiosmtplib.SMTP(hostname=settings.SMTP_HOST, port=settings.SMTP_PORT) as smtp:
                await smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                await smtp.send_message(message)
            
            logger.info(f"Magic link sent to {email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send magic link to {email}: {str(e)}")
            raise

from typing import Optional
