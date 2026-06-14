from django.contrib import admin
from .models import VolunteerProfile

@admin.register(VolunteerProfile)
class VolunteerProfileAdmin(admin.ModelAdmin):
    list_display = ('volunteer_id', 'get_full_name', 'city', 'state', 'availability', 'status', 'created_at')
    list_filter = ('status', 'availability', 'gender')
    search_fields = ('volunteer_id', 'user__first_name', 'user__last_name', 'user__email', 'city', 'skills')
    ordering = ('-created_at',)

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_full_name.short_description = 'Full Name'
