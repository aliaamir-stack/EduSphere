import httpx
from config import settings
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class N8nWebhook:
    @staticmethod
    async def trigger_event(event_type: str, data: Dict[str, Any]):
        """Trigger n8n webhook for various events"""
        if not settings.N8N_WEBHOOK_URL:
            logger.warning("N8N_WEBHOOK_URL not configured")
            return
        
        try:
            payload = {
                "event": event_type,
                "data": data,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    settings.N8N_WEBHOOK_URL,
                    json=payload,
                    timeout=10.0
                )
                response.raise_for_status()
                logger.info(f"n8n webhook triggered for event: {event_type}")
        except Exception as e:
            logger.error(f"Failed to trigger n8n webhook: {str(e)}")

from datetime import datetime
