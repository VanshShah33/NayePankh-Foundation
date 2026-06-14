from django.contrib import admin
from .models import Attendance

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('volunteer', 'event', 'date', 'status', 'total_hours', 'is_qr_scanned')
    list_filter = ('status', 'is_qr_scanned', 'date', 'event')
    search_fields = ('volunteer__username', 'volunteer__email', 'event__name')
    ordering = ('-date',)
