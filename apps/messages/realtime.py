# Python modules
import logging

# Channels modules
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)


def group_name(channel_id: int) -> str:
    """Returns the channel-layer group name for a chat channel."""
    return f"chat_{channel_id}"


def broadcast_channel_event(channel_id: int, event: str, **payload) -> None:
    """
    Tells every WebSocket client in a channel that its messages changed.

    event is "created", "updated" or "deleted". Errors are logged, never
    raised, so a Redis outage cannot break the HTTP request.
    """
    layer = get_channel_layer()
    if layer is None:
        return
    try:
        async_to_sync(layer.group_send)(
            group_name(channel_id),
            {"type": "chat_event", "event": event, **payload},
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Broadcast failed: channel=%s error=%s", channel_id, exc)
