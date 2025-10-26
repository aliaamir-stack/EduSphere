from jose import JWTError, jwt
from datetime import datetime, timedelta
from config import settings
from utils.exceptions import InvalidToken

def verify_token(token: str) -> dict:
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        raise InvalidToken()

def get_user_from_token(token: str) -> str:
    """Extract user_id from token"""
    payload = verify_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise InvalidToken()
    return user_id
