import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Conversation, Message


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']

        if not self.user.is_authenticated:
            await self.close()
            return

        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']

        is_participant = await self.check_participant()
        if not is_participant:
            await self.close()
            return

        self.room_group_name = f'chat_{self.conversation_id}'

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        messages = await self.get_messages()
        for msg in messages:
            await self.send(text_data=json.dumps({
                'message': msg['content'],
                'sender': msg['sender']
            }))

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        message_content = data['message'].strip()

        if not message_content:
            return

        await self.save_message(message_content)

        await self.channel_layer.group_send(
            self.room_group_name,
            {'type': 'chat_message', 'message': message_content, 'sender': self.user.username}
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'message': event['message'],
            'sender': event['sender']
        }))

    @database_sync_to_async
    def check_participant(self):
        try:
            conversation = Conversation.objects.get(id=self.conversation_id)
            return conversation.participants.filter(id=self.user.id).exists()
        except Conversation.DoesNotExist:
            return False

    @database_sync_to_async
    def save_message(self, content):
        conversation = Conversation.objects.get(id=self.conversation_id)
        Message.objects.create(conversation=conversation, sender=self.user, content=content)

    @database_sync_to_async
    def get_messages(self):
        conversation = Conversation.objects.get(id=self.conversation_id)
        messages = conversation.messages.all()
        return [{'content': m.content, 'sender': m.sender.username} for m in messages]