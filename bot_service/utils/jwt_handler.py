import jwt
from datetime import datetime, timedelta
from config import SECRET_KEY, ALGORITHM
from utils.exceptions import InvalidTokenException

def verify_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        student_id: str = payload.get("sub")
        if student_id is None:
            raise InvalidTokenException()
        return {"student_id": student_id}
    except jwt.ExpiredSignatureError:
        raise InvalidTokenException()
    except jwt.InvalidTokenError:
        raise InvalidTokenException()
