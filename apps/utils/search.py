# Django modules
from django.db.models import Q

# Django REST Framework
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

# drf-spectacular modules
from drf_spectacular.utils import OpenApiParameter, extend_schema

# Project modules
from apps.channels.models import Channel
from apps.messages.models import Message
from apps.teams.models import Team
from apps.users.models import CustomUser

MIN_QUERY_LENGTH = 2
LIMIT = 10
MESSAGE_LIMIT = 20


def _name(user: CustomUser) -> str:
    full = f"{user.first_name} {user.last_name}".strip()
    return full or user.email


class GlobalSearchView(APIView):
    """
    GET /api/search/?q=<text>

    One search across four entity types, limited to what the user may see:
      - people:   active users by email, first or last name
      - teams:    teams the user owns or belongs to, by name or description
      - channels: channels in those teams (private ones only for their members)
      - messages: message text in channels the user can read
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Search people, teams, channels and messages",
        tags=["Search"],
        parameters=[
            OpenApiParameter(
                name="q",
                type=str,
                required=True,
                description=f"Search text, at least {MIN_QUERY_LENGTH} characters.",
            ),
        ],
    )
    def get(self, request: Request) -> Response:
        query = (request.query_params.get("q") or "").strip()
        empty = {"people": [], "teams": [], "channels": [], "messages": []}
        if len(query) < MIN_QUERY_LENGTH:
            return Response({"query": query, "results": empty})

        user = request.user
        my_teams = Team.objects.filter(Q(owner=user) | Q(members=user)).distinct()

        people = (
            CustomUser.objects.filter(is_active=True)
            .filter(
                Q(email__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
            )
            .order_by("first_name", "email")[:LIMIT]
        )

        teams = (
            my_teams.filter(Q(name__icontains=query) | Q(description__icontains=query))
            .order_by("name")[:LIMIT]
        )

        visible_channels = (
            Channel.objects.filter(team__in=my_teams, delete_at__isnull=True)
            .filter(Q(is_private=False) | Q(members=user) | Q(team__owner=user))
            .distinct()
        )

        channels = (
            visible_channels.filter(Q(name__icontains=query) | Q(description__icontains=query))
            .select_related("team")
            .order_by("team__name", "name")[:LIMIT]
        )

        messages = (
            Message.objects.filter(channel__in=visible_channels, content__icontains=query)
            .select_related("author", "channel", "channel__team")
            .order_by("-created_at")[:MESSAGE_LIMIT]
        )

        return Response({
            "query": query,
            "results": {
                "people": [
                    {"id": u.id, "name": _name(u), "email": u.email}
                    for u in people
                ],
                "teams": [
                    {"id": t.id, "name": t.name, "description": t.description or ""}
                    for t in teams
                ],
                "channels": [
                    {
                        "id": c.id,
                        "name": c.name,
                        "is_private": c.is_private,
                        "team_id": c.team_id,
                        "team_name": c.team.name,
                    }
                    for c in channels
                ],
                "messages": [
                    {
                        "id": m.id,
                        "content": m.content,
                        "author": _name(m.author),
                        "created_at": m.created_at,
                        "channel_id": m.channel_id,
                        "channel_name": m.channel.name,
                        "team_id": m.channel.team_id,
                        "team_name": m.channel.team.name,
                    }
                    for m in messages
                ],
            },
        })
