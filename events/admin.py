from django.contrib import admin
from .models import Event, EventRegistration, EventFeedback, Announcement

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('event_id', 'name', 'category', 'date', 'location', 'required_volunteers', 'status')
    list_filter = ('category', 'status', 'date')
    search_fields = ('event_id', 'name', 'location')
    ordering = ('-date',)

@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = ('volunteer', 'event', 'status', 'registered_at')
    list_filter = ('status', 'event')
    search_fields = ('volunteer__username', 'volunteer__email', 'event__name')

@admin.register(EventFeedback)
class EventFeedbackAdmin(admin.ModelAdmin):
    list_display = ('registration', 'rating', 'created_at')
    list_filter = ('rating',)

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'target_audience', 'created_by', 'created_at')
    list_filter = ('target_audience', 'created_at')
