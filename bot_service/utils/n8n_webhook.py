import httpx
import asyncio
from config import N8N_WEBHOOK_URL
import logging

logger = logging.getLogger(__name__)

async def trigger_webhook(event_type: str, data: dict):
    """
    Trigger n8n webhook for bot events
    
    Args:
        event_type: Type of event (message_received, conversation_created, etc.)
        data: Event data payload
    """
    try:
        payload = {
            "event": event_type,
            "service": "bot_service",
            "data": data
        }
        
        async with httpx.AsyncClient() as client:
            await client.post(
                N8N_WEBHOOK_URL,
                json=payload,
                timeout=10.0
            )
    except Exception as e:
        logger.error(f"Failed to trigger webhook: {str(e)}")
        # Don't raise - webhook failure shouldn't break the main flow
