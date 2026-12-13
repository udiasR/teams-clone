from django.contrib.admin import(
    ModelAdmin,
    register
) 

#Project imports
from apps.teams.models import Team,TeamMembership


@register(Team)
class TeamAdmin(ModelAdmin):
    list_display = (
        'id',
        'name', 
        'owner',
    )
    search_fields = (
        'name', 
        'owner__email',
        'owner__first_name',
    )
    list_filter = ('owner',)

@register(TeamMembership)
class TeamMembershipAdmin(ModelAdmin):
    list_display = (
        'id', 
        'team', 
        'user', 
        'role',
    )
    search_fields = (
        'team__name', 
        'user__email',
        'user__first_name', 
        'role',
    )
    list_filter = ('role',)

