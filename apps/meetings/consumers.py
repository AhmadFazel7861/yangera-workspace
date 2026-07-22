import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Meeting

# Tracks which users are currently connected to each room, in-memory.
# Fine for a single-server InMemoryChannelLayer setup (per Phase 27's
# own documented scaling note) — would need to move to a shared store
# (e.g. Redis) if ever scaled across multiple server processes.
_room_participants = {}


class SignalingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"meeting_{self.room_id}"
        self.user = self.scope["user"]

        if not self.user.is_authenticated:
            await self.close()
            return

        is_participant = await self._check_is_participant()
        if not is_participant:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        avatar_url = await self._get_avatar_url()
        display_name = self.user.get_full_name() or self.user.username

        existing_users = _room_participants.get(self.room_id, [])
        await self.send(text_data=json.dumps({
            "type": "existing_participants",
            "participants": existing_users,
        }))

        _room_participants.setdefault(self.room_id, [])
        _room_participants[self.room_id].append({
            "user_id": self.user.id,
            "username": display_name,
            "avatar_url": avatar_url,
        })

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "signal_message",
                "message": {
                    "type": "user_joined",
                    "user_id": self.user.id,
                    "username": display_name,
                    "avatar_url": avatar_url,
                },
            },
        )

    @database_sync_to_async
    def _check_is_participant(self):
        try:
            meeting = Meeting.objects.get(room_id=self.room_id)
            return meeting.is_participant(self.user)
        except Meeting.DoesNotExist:
            return False

    @database_sync_to_async
    def _get_avatar_url(self):
        url = self.user.profile.avatar_url
        return url() if callable(url) else url

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            if self.room_id in _room_participants:
                _room_participants[self.room_id] = [
                    p for p in _room_participants[self.room_id] if p["user_id"] != self.user.id
                ]
                if not _room_participants[self.room_id]:
                    del _room_participants[self.room_id]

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
        data["sender_id"] = self.user.id

        await self.channel_layer.group_send(
            self.room_group_name,
            {"type": "signal_message", "message": data},
        )

    async def signal_message(self, event):
        message = event["message"]
        if message.get("sender_id") == self.user.id:
            return
        # Only deliver targeted messages (offer/answer/ice_candidate) to their
        # intended recipient. Untargeted messages (user_joined, user_left,
        # mic_state, camera_state) broadcast to everyone else in the room.
        target_id = message.get("target_id")
        if target_id is not None and target_id != self.user.id:
            return
        await self.send(text_data=json.dumps(message))