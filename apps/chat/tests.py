from apps.accounts.test_utils import BaseTestCase

from .models import Conversation


class ConversationTests(BaseTestCase):

    def test_get_or_create_between_returns_same_conversation_regardless_of_order(self):
        user_a = self.create_employee("user_a")
        user_b = self.create_employee("user_b")

        conversation_1 = Conversation.get_or_create_between(user_a, user_b)
        conversation_2 = Conversation.get_or_create_between(user_b, user_a)  # reversed order

        self.assertEqual(conversation_1.id, conversation_2.id)

    def test_get_or_create_between_creates_only_one_row(self):
        user_a = self.create_employee("user_a")
        user_b = self.create_employee("user_b")

        Conversation.get_or_create_between(user_a, user_b)
        Conversation.get_or_create_between(user_a, user_b)
        Conversation.get_or_create_between(user_b, user_a)

        self.assertEqual(Conversation.objects.count(), 1)