from django.utils.translation import gettext_lazy as _
from django.apps import AppConfig


class AssigmentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.assigments'
    verbose_name = _("Assignments")
