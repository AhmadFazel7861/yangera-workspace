import json

from channels.generic.websocket import AsyncWebsocketConsumer


class SignalingConsumer(AsyncWebsocketConsumer):
    """
    Relays WebRTC signaling messages (offers, answers, ICE candidates)
    between participants in the same meeting room. This consumer does
    NOT touch the actual audio/video — that flows directly between
    browsers once WebRTC connections are established. This is purely
    the "handshake" layer that helps browsers find and connect to
    each other.
    """

    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"meeting_{self.room_id}"
        self.user = self.scope["user"]

        if not self.user.is_authenticated:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        # Tell everyone else in the room that a new participant joined.
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "signal_message",
                "message": {
                    "type": "user_joined",
                    "user_id": self.user.id,
                    "username": self.user.get_full_name() or self.user.username,
                },
            },
        )

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "signal_message",
                    "message": {"type": "user_left", "user_id": self.user.id},
                },
            )
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        # Attach who sent this message, then relay to everyone else in the room.
        data["sender_id"] = self.user.id

        await self.channel_layer.group_send(
            self.room_group_name,
            {"type": "signal_message", "message": data},
        )

    async def signal_message(self, event):
        message = event["message"]
        # Don't echo a message back to its own sender.
        if message.get("sender_id") == self.user.id:
            return
        await self.send(text_data=json.dumps(message))