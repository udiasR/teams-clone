from settings.base import *  # noqa: F401,F403

RATELIMIT_ENABLE = False

# Tests do not need Redis for WebSocket broadcasts.
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
