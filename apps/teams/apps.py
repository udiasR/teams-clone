from django.utils.translation import gettext_lazy as _
from django.apps import AppConfig


class TeamConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.teams'
    verbose_name = _("Teams")
    label = 'team'
