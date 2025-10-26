import google.generativeai as genai
from config import GOOGLE_API_KEY, BOT_SYSTEM_PROMPT
from utils.exceptions import GoogleAPIException
import asyncio

genai.configure(api_key=GOOGLE_API_KEY)

class GeminiService:
    def __init__(self):
        self.model = genai.GenerativeModel('gemini-pro')
        self.system_prompt = BOT_SYSTEM_PROMPT

    async def generate_response(self, user_message: str, conversation_history: list) -> dict:
        """
        Generate AI response using Google Gemini API
        
        Args:
            user_message: The student's question/message
            conversation_history: List of previous messages for context
        
        Returns:
            dict with response and token count
        """
        try:
            # Build conversation context
            messages = []
            
            # Add system prompt as context
            messages.append({
                "role": "user",
                "parts": [self.system_prompt]
            })
            messages.append({
                "role": "model",
                "parts": ["I understand. I'm here to help you with your studies, provide tutoring, and keep you motivated. How can I assist you today?"]
            })
            
            # Add conversation history
            for msg in conversation_history[-10:]:  # Keep last 10 messages for context
                messages.append({
                    "role": "user" if msg["role"] == "user" else "model",
                    "parts": [msg["content"]]
                })
            
            # Add current message
            messages.append({
                "role": "user",
                "parts": [user_message]
            })
            
            # Generate response
            response = await asyncio.to_thread(
                self.model.generate_content,
                user_message,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.7,
                    top_p=0.95,
                    top_k=40,
                    max_output_tokens=1024,
                )
            )
            
            if not response.text:
                raise GoogleAPIException("Empty response from AI service")
            
            return {
                "response": response.text,
                "tokens_used": 0  # Gemini doesn't expose token count in free tier
            }
            
        except Exception as e:
            if "API key" in str(e):
                raise GoogleAPIException("Invalid Google API key")
            elif "rate limit" in str(e).lower():
                raise GoogleAPIException("Rate limit exceeded")
            else:
                raise GoogleAPIException(f"Error: {str(e)}")

gemini_service = GeminiService()
