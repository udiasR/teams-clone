"""
Fill the database with a ready-made demo: users, two teams, channels,
messages in three languages, assignments with submissions, and a
"Moderators" admin role.

    python manage.py seed_demo

Safe to run more than once: existing records are reused, not duplicated.
"""
from datetime import timedelta

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.assigments.models import Assignment_Submissions, Assignments
from apps.channels.models import Channel, ChannelMembership
from apps.messages.models import Message
from apps.teams.models import Team, TeamMembership
from apps.users.models import CustomUser

PASSWORD = "demo12345"

USERS = [
    # email, first name, last name, role in the demo
    ("admin@demo.com", "Site", "Admin", "superuser"),
    ("moderator@demo.com", "Moderator", "Demo", "moderator"),
    ("john@demo.com", "John", "Snow", "user"),
    ("aruzhan@demo.com", "Aruzhan", "Bekova", "user"),
    ("daniyar@demo.com", "Daniyar", "Omarov", "user"),
    ("madina@demo.com", "Madina", "Seitkali", "user"),
]

MODERATOR_MODELS = [Team, TeamMembership, Channel, ChannelMembership, Message, Assignments, Assignment_Submissions]


class Command(BaseCommand):
    help = "Create demo users, teams, channels, messages, assignments and a Moderators role"

    @transaction.atomic
    def handle(self, *args, **options):
        users = {email.split("@")[0]: self._user(email, first, last, role) for email, first, last, role in USERS}
        self._moderators_group(users["moderator"])

        john, aruzhan, daniyar, madina = users["john"], users["aruzhan"], users["daniyar"], users["madina"]

        physics = self._team("Physics club", "Lab work, homework and exam prep", john,
                             [(john, "admin"), (aruzhan, "member"), (daniyar, "member")])
        robotics = self._team("Robotics lab", "Arduino projects and competitions", daniyar,
                              [(daniyar, "admin"), (aruzhan, "member")])

        general = self._channel(physics, "general", "Everything about the club")
        self._channel(physics, "announcements", "Deadlines and news")
        lab = self._channel(physics, "lab-group", "Private channel for the lab pair", private=True, members=[john, aruzhan])
        builds = self._channel(robotics, "builds", "Photos and notes from builds")

        self._messages(general, [
            (john, "Welcome to the Physics club! Lab 1 is on Monday at 10:00.", None),
            (aruzhan, "Thanks! Do we need to bring our own calculators?", 1),
            (john, "Yes, please bring them.", 2),
            (daniyar, "Сегодня разберём задачи по кинематике.", None),
            (aruzhan, "Зертханалық жұмыс есебін жүктедім.", None),
        ])
        self._messages(lab, [
            (john, "Aruzhan, please check the measurements table before Friday.", None),
            (aruzhan, "Done, I fixed two values in the physics lab table.", None),
        ])
        self._messages(builds, [
            (daniyar, "The line-following robot works now!", None),
        ])

        today = timezone.localdate()
        report = self._assignment(physics, "Lab report 1: Pendulum",
                                  "Measure the period of a pendulum for five lengths and plot T against the square root of L.",
                                  today + timedelta(days=7), 100)
        quiz = self._assignment(physics, "Kinematics quiz",
                                "Solve the ten kinematics problems from chapter 2.",
                                today - timedelta(days=3), 20)

        self._submission(report, aruzhan, "completed", 92, "lab-report-aruzhan.txt")
        self._submission(report, daniyar, "upcoming", 0)
        self._submission(quiz, aruzhan, "completed_late", 15, "quiz-aruzhan.txt")
        self._submission(quiz, daniyar, "overdue", 0)

        self.stdout.write(self.style.SUCCESS("Demo data is ready. Password for every demo account: " + PASSWORD))
        for email, _, _, role in USERS:
            self.stdout.write(f"  {email:<22} {role}")
        self.stdout.write(f"  (madina@demo.com is in no team: use her to show inviting a member)")

    # ---------- helpers ----------

    def _user(self, email, first, last, role):
        user = CustomUser.objects.filter(email=email).first()
        if user is None:
            if role == "superuser":
                user = CustomUser.objects.create_superuser(email=email, password=PASSWORD, first_name=first, last_name=last)
            else:
                user = CustomUser.objects.create_user(email=email, password=PASSWORD, first_name=first, last_name=last)
        if role == "moderator" and not user.is_staff:
            user.is_staff = True
            user.save(update_fields=["is_staff"])
        return user

    def _moderators_group(self, moderator):
        group, _ = Group.objects.get_or_create(name="Moderators")
        types = ContentType.objects.get_for_models(*MODERATOR_MODELS).values()
        group.permissions.set(Permission.objects.filter(content_type__in=types))
        moderator.groups.add(group)

    def _team(self, name, description, owner, members):
        team, _ = Team.objects.get_or_create(name=name, owner=owner, defaults={"description": description})
        for user, role in members:
            TeamMembership.objects.get_or_create(team=team, user=user, defaults={"role": role})
        return team

    def _channel(self, team, name, description, private=False, members=()):
        channel, _ = Channel.objects.get_or_create(team=team, name=name, defaults={"description": description, "is_private": private})
        for user in members:
            ChannelMembership.objects.get_or_create(channel=channel, user=user)
        return channel

    def _messages(self, channel, rows):
        if Message.objects.filter(channel=channel).exists():
            return
        created = []
        for author, content, reply_to in rows:
            parent = created[reply_to - 1] if reply_to else None
            created.append(Message.objects.create(channel=channel, author=author, content=content, parent_message=parent))

    def _assignment(self, team, title, description, due, points):
        assignment, _ = Assignments.objects.get_or_create(
            team_id=team, title=title,
            defaults={"description": description, "due_data": due, "max_points": points},
        )
        return assignment

    def _submission(self, assignment, student, status, points, filename=None):
        sub, created = Assignment_Submissions.objects.get_or_create(assigment=assignment, student_id=student)
        if not created:
            return
        sub.status = status
        sub.points_awarded = points
        if status.startswith("completed"):
            sub.submitted = True
            sub.submitted_at = timezone.now()
        if filename:
            sub.file.save(filename, ContentFile(f"{assignment.title}\nSubmitted by {student.first_name}.\n".encode()), save=False)
        sub.save()
