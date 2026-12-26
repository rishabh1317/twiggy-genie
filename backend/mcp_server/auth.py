
from contextvars import ContextVar
from contextlib import contextmanager

import jwt

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

from backend.database import SessionLocal
from backend.models import User
from backend.services.security import decode_access_token


current_mcp_user_id: ContextVar[str | None] = ContextVar(
    "current_mcp_user_id",
    default=None
)


class MCPAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)

        authorization = headers.get(
            "authorization",
            ""
        )

        scheme, _, token = authorization.partition(" ")

        if scheme.lower() != "bearer" or not token:

            response = JSONResponse(
                {"detail": "Bearer token required"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"}
            )

            await response(scope, receive, send)
            return

        try:

            user_id = decode_access_token(token)

            if not isinstance(user_id, str) or not user_id:
                raise ValueError("Invalid token subject")

        except (jwt.InvalidTokenError, ValueError):

            response = JSONResponse(
                {"detail": "Invalid or expired token"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"}
            )

            await response(scope, receive, send)
            return

        context_token = current_mcp_user_id.set(user_id)

        try:
            await self.app(scope, receive, send)

        finally:
            current_mcp_user_id.reset(context_token)


@contextmanager
def mcp_user_session():

    user_id = current_mcp_user_id.get()

    if user_id is None:
        raise ValueError("Authentication required")

    db = SessionLocal()

    try:

        user = db.get(User, user_id)

        if user is None:
            raise ValueError("Authenticated user not found")

        yield db, user

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
