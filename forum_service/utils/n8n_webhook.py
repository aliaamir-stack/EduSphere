import httpx
from config import settings
import json
from typing import Optional, Dict, Any
import asyncio

async def trigger_webhook(event: str, data: Dict[str, Any], user_id: Optional[str] = None):
    """Trigger n8n webhook for forum events"""
    if not settings.N8N_WEBHOOK_URL:
        return
    
    try:
        payload = {
            "event": event,
            "service": settings.SERVICE_NAME,
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "data": data
        }
        
        async with httpx.AsyncClient() as client:
            await client.post(
                settings.N8N_WEBHOOK_URL,
                json=payload,
                timeout=5.0
            )
    except Exception as e:
        print(f"[n8n] Webhook trigger failed for event '{event}': {str(e)}")

from datetime import datetime
