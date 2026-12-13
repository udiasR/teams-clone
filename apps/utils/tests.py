"""
Tests for the global search endpoint and the WebSocket JWT login.

  GET /api/search/?q=<text>
  ws  /ws/chat/<channel_id>/?token=<access token>
"""
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.channels.models import Channel, ChannelMembership
from apps.messages.models import Message
from apps.teams.models import Team, TeamMembership
from apps.users.models import CustomUser


def make_world(test):
    test.alice = CustomUser.objects.create_user(
        email="alice@test.com", password="pass1234", first_name="Alice", last_name="Lee"
    )
    test.bob = CustomUser.objects.create_user(
        email="bob@test.com", password="pass1234", first_name="Bob", last_name="Kim"
    )
    test.team = Team.objects.create(name="Physics club", description="Lab work", owner=test.alice)
    test.other_team = Team.objects.create(name="Physics secret", owner=test.bob)
    TeamMembership.objects.create(team=test.team, user=test.alice, role="admin")
    TeamMembership.objects.create(team=test.other_team, user=test.bob, role="admin")
    test.general = Channel.objects.create(name="physics-general", team=test.team)
    test.private = Channel.objects.create(name="physics-private", team=test.team, is_private=True)
    test.hidden = Channel.objects.create(name="physics-hidden", team=test.other_team)
    Message.objects.create(author=test.alice, channel=test.general, content="Physics lab at 10")
    Message.objects.create(author=test.bob, channel=test.hidden, content="Physics answers")


class GlobalSearchTestCase(APITestCase):

    def setUp(self):
        self.client = APIClient()
        make_world(self)
        self.url = reverse("global-search")

    def test_requires_authentication(self):
        self.assertEqual(self.client.get(self.url, {"q": "physics"}).status_code, 401)

    def test_short_query_returns_empty_groups(self):
        self.client.force_authenticate(self.alice)
        data = self.client.get(self.url, {"q": "p"}).data["results"]
        self.assertEqual(data, {"people": [], "teams": [], "channels": [], "messages": []})

    def test_finds_four_entity_types(self):
        self.client.force_authenticate(self.alice)
        r = self.client.get(self.url, {"q": "physics"}).data["results"]
        self.assertEqual([t["name"] for t in r["teams"]], ["Physics club"])
        self.assertIn("physics-general", [c["name"] for c in r["channels"]])
        self.assertEqual([m["content"] for m in r["messages"]], ["Physics lab at 10"])
        people = self.client.get(self.url, {"q": "bob"}).data["results"]["people"]
        self.assertEqual([p["email"] for p in people], ["bob@test.com"])

    def test_hides_other_teams_and_private_channels(self):
        TeamMembership.objects.create(team=self.team, user=self.bob, role="member")
        self.client.force_authenticate(self.bob)
        r = self.client.get(self.url, {"q": "physics"}).data["results"]
        names = [c["name"] for c in r["channels"]]
        self.assertIn("physics-general", names)
        self.assertNotIn("physics-private", names)
        ChannelMembership.objects.create(channel=self.private, user=self.bob)
        r = self.client.get(self.url, {"q": "physics-private"}).data["results"]
        self.assertEqual([c["name"] for c in r["channels"]], ["physics-private"])

    def test_alice_cannot_see_bobs_team(self):
        self.client.force_authenticate(self.alice)
        r = self.client.get(self.url, {"q": "secret"}).data["results"]
        self.assertEqual(r["teams"], [])
        r = self.client.get(self.url, {"q": "answers"}).data["results"]
        self.assertEqual(r["messages"], [])


class WebSocketJWTTestCase(TransactionTestCase):

    def setUp(self):
        make_world(self)

    def _connect(self, channel_id, token):
        from settings.asgi import application

        async def run():
            comm = WebsocketCommunicator(application, f"/ws/chat/{channel_id}/?token={token}")
            connected, _ = await comm.connect()
            first = await comm.receive_json_from() if connected else None
            await comm.disconnect()
            return connected, first

        return async_to_sync(run)()

    def test_member_with_valid_token_connects(self):
        connected, first = self._connect(self.general.id, AccessToken.for_user(self.alice))
        self.assertTrue(connected)
        self.assertEqual(first["type"], "connection_established")

    def test_invalid_token_is_rejected(self):
        connected, _ = self._connect(self.general.id, "not-a-token")
        self.assertFalse(connected)

    def test_outsider_is_rejected(self):
        connected, _ = self._connect(self.general.id, AccessToken.for_user(self.bob))
        self.assertFalse(connected)
