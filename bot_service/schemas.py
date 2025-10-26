from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class MessageSchema(BaseModel):
    role: str
    content: str
    created_at: datetime
    tokens_used: int = 0

    class Config:
        from_attributes = True

class ConversationSchema(BaseModel):
    id: int
    student_id: str
    title: Optional[str]
    created_at: datetime
    updated_at: datetime
    is_active: bool
    messages: List[MessageSchema] = []

    class Config:
        from_attributes = True

class ChatRequestSchema(BaseModel):
    message: str
    conversation_id: Optional[int] = None
    context: Optional[str] = None  # Additional context about the question

class ChatResponseSchema(BaseModel):
    conversation_id: int
    message_id: int
    response: str
    tokens_used: int
    created_at: datetime

class FeedbackSchema(BaseModel):
    message_id: int
    rating: int  # 1-5
    feedback_text: Optional[str] = None

class ConversationListSchema(BaseModel):
    id: int
    title: Optional[str]
    created_at: datetime
    updated_at: datetime
    message_count: int
