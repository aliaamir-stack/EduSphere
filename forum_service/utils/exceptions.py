from fastapi import HTTPException, status

class ForumException(HTTPException):
    """Base exception for forum service"""
    pass

class ForumNotFound(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Forum not found"
        )

class ForumPostNotFound(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Forum post not found"
        )

class ForumReplyNotFound(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Forum reply not found"
        )

class AccessRequestNotFound(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Access request not found"
        )

class UnauthorizedAccess(ForumException):
    def __init__(self, detail: str = "You don't have permission to perform this action"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )

class AlreadyMember(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member of this forum"
        )

class NotMember(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not a member of this forum"
        )

class PrivateForumAccess(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This is a private forum. You need to request access."
        )

class InvalidToken(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

class UserNotFound(ForumException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
