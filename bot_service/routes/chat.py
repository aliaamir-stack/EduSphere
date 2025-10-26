from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from database import get_db
from models import Conversation, Message
from schemas import ChatRequestSchema, ChatResponseSchema, ConversationListSchema
from utils.jwt_handler import verify_token
from utils.gemini_service import gemini_service
from utils.exceptions import ConversationNotFoundException, InvalidInputException
from utils.n8n_webhook import trigger_webhook
from datetime import datetime

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/message", response_model=ChatResponseSchema)
async def send_message(
    request: ChatRequestSchema,
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Send a message to the AI tutor and get a response
    """
    # Verify token
    if not authorization or not authorization.startswith("Bearer "):
        raise InvalidInputException("Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    token_data = verify_token(token)
    student_id = token_data["student_id"]
    
    # Validate input
    if not request.message or len(request.message.strip()) == 0:
        raise InvalidInputException("Message cannot be empty")
    
    if len(request.message) > 5000:
        raise InvalidInputException("Message is too long (max 5000 characters)")
    
    # Get or create conversation
    if request.conversation_id:
        result = await db.execute(
            select(Conversation).where(
                (Conversation.id == request.conversation_id) &
                (Conversation.student_id == student_id)
            )
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise ConversationNotFoundException()
    else:
        # Create new conversation
        conversation = Conversation(
            student_id=student_id,
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message
        )
        db.add(conversation)
        await db.flush()
    
    # Get conversation history
    result = await db.execute(
        select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at)
    )
    history = result.scalars().all()
    history_list = [{"role": msg.role, "content": msg.content} for msg in history]
    
    # Generate AI response
    ai_response = await gemini_service.generate_response(request.message, history_list)
    
    # Save user message
    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.message
    )
    db.add(user_msg)
    await db.flush()
    
    # Save AI response
    assistant_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=ai_response["response"],
        tokens_used=ai_response.get("tokens_used", 0)
    )
    db.add(assistant_msg)
    
    # Update conversation
    conversation.updated_at = datetime.utcnow()
    
    await db.commit()
    
    # Trigger webhook
    await trigger_webhook("message_received", {
        "student_id": student_id,
        "conversation_id": conversation.id,
        "message_length": len(request.message)
    })
    
    return ChatResponseSchema(
        conversation_id=conversation.id,
        message_id=assistant_msg.id,
        response=ai_response["response"],
        tokens_used=ai_response.get("tokens_used", 0),
        created_at=assistant_msg.created_at
    )

@router.get("/conversations", response_model=list[ConversationListSchema])
async def get_conversations(
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all conversations for the authenticated student
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise InvalidInputException("Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    token_data = verify_token(token)
    student_id = token_data["student_id"]
    
    result = await db.execute(
        select(Conversation)
        .where(Conversation.student_id == student_id)
        .order_by(desc(Conversation.updated_at))
    )
    conversations = result.scalars().all()
    
    return [
        ConversationListSchema(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=len(conv.messages)
        )
        for conv in conversations
    ]

@router.get("/conversation/{conversation_id}")
async def get_conversation(
    conversation_id: int,
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific conversation with all messages
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise InvalidInputException("Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    token_data = verify_token(token)
    student_id = token_data["student_id"]
    
    result = await db.execute(
        select(Conversation).where(
            (Conversation.id == conversation_id) &
            (Conversation.student_id == student_id)
        )
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise ConversationNotFoundException()
    
    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at
            }
            for msg in conversation.messages
        ]
    }

@router.delete("/conversation/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a conversation
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise InvalidInputException("Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    token_data = verify_token(token)
    student_id = token_data["student_id"]
    
    result = await db.execute(
        select(Conversation).where(
            (Conversation.id == conversation_id) &
            (Conversation.student_id == student_id)
        )
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise ConversationNotFoundException()
    
    await db.delete(conversation)
    await db.commit()
    
    await trigger_webhook("conversation_deleted", {
        "student_id": student_id,
        "conversation_id": conversation_id
    })
    
    return {"message": "Conversation deleted successfully"}
