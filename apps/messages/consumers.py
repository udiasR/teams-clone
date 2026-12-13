# Python modules
import json

# Channels modules
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

# Project modules
from apps.channels.models import Channel
from .async_utils import fetch_message_stats_async, process_message_async
from .models import Message
from .realtime import group_name


@database_sync_to_async
def user_can_access_channel(user, channel_id: str) -> bool:
    """Same rule as the REST API: the user must belong to the channel's team."""
    channel = Channel.objects.select_related("team").filter(id=channel_id).first()
    if channel is None:
        return False
    team = channel.team
    if team.owner_id == user.id:
        return True
    if not team.members.filter(id=user.id).exists():
        return False
    if channel.is_private:
        return channel.members.filter(id=user.id).exists()
    return True


@database_sync_to_async
def save_message(user, channel_id: str, content: str) -> Message:
    """Persists a message sent over the WebSocket."""
    return Message.objects.create(author=user, channel_id=channel_id, content=content)


class ChatConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time chat within a channel."""

    async def connect(self) -> None:
        """Authenticates the user, checks channel access and joins the group."""
        self.channel_id: str = self.scope["url_route"]["kwargs"]["channel_id"]
        self.room_group_name: str = group_name(self.channel_id)

        user = self.scope["user"]
        if not user.is_authenticated or not await user_can_access_channel(user, self.channel_id):
            await self.close()
            return

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name,
        )
        await self.accept()

        stats: dict = await fetch_message_stats_async(self.channel_id)
        await self.send(text_data=json.dumps({
            "type": "connection_established",
            "message": "You're now connected.",
            "stats": stats,
        }))

    async def disconnect(self, _close_code: int) -> None:
        """Removes the client from the channel group on disconnect."""
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name,
        )

    async def receive(self, text_data: str) -> None:
        """Validates, saves and broadcasts a message sent over the socket."""
        data: dict = json.loads(text_data)
        raw_content: str = data.get("message", "")

        result: dict = await process_message_async(raw_content)
        if not result["ok"] or not result["content"]:
            await self.send(text_data=json.dumps({
                "type": "error",
                "message": result.get("reason", "Message is empty."),
            }))
            return

        user = self.scope["user"]
        message = await save_message(user, self.channel_id, result["content"])

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_event",
                "event": "created",
                "message_id": message.id,
                "message": message.content,
                "sender": user.email,
                "sender_id": user.id,
            },
        )

    async def chat_event(self, event: dict) -> None:
        """Forwards a created / updated / deleted event to this client."""
        await self.send(text_data=json.dumps({
            "type": "chat",
            "event": event.get("event"),
            "message_id": event.get("message_id"),
            "message": event.get("message"),
            "sender": event.get("sender"),
            "sender_id": event.get("sender_id"),
        }))
