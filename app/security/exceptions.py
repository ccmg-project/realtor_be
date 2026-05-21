"""Shared auth and authorization exceptions."""
from __future__ import annotations

from fastapi import HTTPException
from starlette import status


class AuthenticationError(HTTPException):
    def __init__(self, detail: str = "Invalid authentication credentials"):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


class PermissionDeniedError(HTTPException):
    def __init__(self, detail: str = "Not enough permissions"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class ListingNotFoundError(HTTPException):
    def __init__(self, listing_id: int | None = None):
        detail = "Listing not found" if listing_id is None else f"Listing {listing_id} not found"
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class ListingForbiddenError(HTTPException):
    def __init__(self, detail: str = "You do not have permission to modify this listing"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class ListingValidationError(HTTPException):
    def __init__(self, detail: str = "Invalid listing data"):
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)


class ClientNotFoundError(HTTPException):
    def __init__(self, client_id: int | None = None):
        detail = "Client not found" if client_id is None else f"Client {client_id} not found"
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class ClientForbiddenError(HTTPException):
    def __init__(self, detail: str = "You do not have permission to modify this client"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class ClientValidationError(HTTPException):
    def __init__(self, detail: str = "Invalid client data"):
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)


class ChatNotFoundError(HTTPException):
    def __init__(self, session_id: int | None = None):
        detail = "Chat session not found" if session_id is None else f"Chat session {session_id} not found"
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class ChatForbiddenError(HTTPException):
    def __init__(self, detail: str = "You do not have permission to access this chat session"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class ChatValidationError(HTTPException):
    def __init__(self, detail: str = "Invalid chat data"):
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)


class UserNotFoundError(HTTPException):
    def __init__(self, user_id: int | None = None):
        detail = "User not found" if user_id is None else f"User {user_id} not found"
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class UserValidationError(HTTPException):
    def __init__(self, detail: str = "Invalid user data"):
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)
