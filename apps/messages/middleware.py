# Python modules
from urllib.parse import parse_qs

# Django modules
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

# Channels modules
from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware

# Third-party modules
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def get_user_from_token(raw_token: str):
    """Returns the user an access token belongs to, or AnonymousUser."""
    try:
        token = AccessToken(raw_token)
        return get_user_model().objects.get(id=token["user_id"], is_active=True)
    except (TokenError, KeyError, get_user_model().DoesNotExist):
        return AnonymousUser()


class JWTAuthMiddleware(BaseMiddleware):
    """
    Authenticates WebSocket connections with a JWT access token
    passed as a query parameter: ws://host/ws/chat/<id>/?token=<access>.

    Falls back to the session user set by AuthMiddlewareStack.
    """

    async def __call__(self, scope, receive, send):
        query = parse_qs(scope.get("query_string", b"").decode())
        token = (query.get("token") or [None])[0]
        if token:
            scope["user"] = await get_user_from_token(token)
        return await super().__call__(scope, receive, send)
