from fastapi import HTTPException, status

class BotServiceException(HTTPException):
    def __init__(self, detail: str, status_code: int = status.HTTP_400_BAD_REQUEST):
        super().__init__(status_code=status_code, detail=detail)

class UnauthorizedException(BotServiceException):
    def __init__(self, detail: str = "Unauthorized"):
        super().__init__(detail=detail, status_code=status.HTTP_401_UNAUTHORIZED)

class ConversationNotFoundException(BotServiceException):
    def __init__(self):
        super().__init__(
            detail="Conversation not found",
            status_code=status.HTTP_404_NOT_FOUND
        )

class InvalidTokenException(BotServiceException):
    def __init__(self):
        super().__init__(
            detail="Invalid or expired token",
            status_code=status.HTTP_401_UNAUTHORIZED
        )

class GoogleAPIException(BotServiceException):
    def __init__(self, detail: str = "Error communicating with AI service"):
        super().__init__(
            detail=detail,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE
        )

class RateLimitException(BotServiceException):
    def __init__(self):
        super().__init__(
            detail="Rate limit exceeded. Please try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS
        )

class InvalidInputException(BotServiceException):
    def __init__(self, detail: str = "Invalid input provided"):
        super().__init__(detail=detail, status_code=status.HTTP_400_BAD_REQUEST)
