from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import BotFeedback, Message
from schemas import FeedbackSchema
from utils.jwt_handler import verify_token
from utils.exceptions import InvalidInputException
from utils.n8n_webhook import trigger_webhook
from datetime import datetime

router = APIRouter(prefix="/feedback", tags=["feedback"])

@router.post("/rate")
async def submit_feedback(
    feedback: FeedbackSchema,
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Submit feedback/rating for a bot response
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise InvalidInputException("Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    token_data = verify_token(token)
    student_id = token_data["student_id"]
    
    # Validate rating
    if feedback.rating < 1 or feedback.rating > 5:
        raise InvalidInputException("Rating must be between 1 and 5")
    
    # Verify message exists
    result = await db.execute(
        select(Message).where(Message.id == feedback.message_id)
    )
    message = result.scalar_one_or_none()
    
    if not message:
        raise InvalidInputException("Message not found")
    
    # Create feedback
    bot_feedback = BotFeedback(
        message_id=feedback.message_id,
        student_id=student_id,
        rating=feedback.rating,
        feedback_text=feedback.feedback_text
    )
    db.add(bot_feedback)
    await db.commit()
    
    # Trigger webhook
    await trigger_webhook("feedback_submitted", {
        "student_id": student_id,
        "message_id": feedback.message_id,
        "rating": feedback.rating
    })
    
    return {"message": "Feedback submitted successfully"}
