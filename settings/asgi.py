#Python modules
import os
from decouple import config

env_id = config("TEAMS_ENV_ID", default="prod")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"settings.env.{env_id}")

#Django modules
from django.core.asgi import get_asgi_application
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler

# Daphne does not serve static files on its own; this lets it serve the
# admin panel's CSS, JS and images from /static/.
django_asgi_app = ASGIStaticFilesHandler(get_asgi_application())

#Project modules
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack # AuthMiddlewareStack = AuthMiddleware + SessionMiddleware + CookieMiddleware
from apps.messages import routing
from apps.messages.middleware import JWTAuthMiddleware

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        JWTAuthMiddleware(
            URLRouter(
                routing.websocket_urlpatterns
            )
        )
    )
})
