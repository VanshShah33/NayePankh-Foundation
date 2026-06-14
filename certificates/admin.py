from django.contrib import admin
from .models import Certificate

@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('certificate_number', 'volunteer', 'event', 'issue_date', 'total_hours', 'verification_code')
    list_filter = ('issue_date', 'event')
    search_fields = ('certificate_number', 'verification_code', 'volunteer__username', 'volunteer__email', 'event__name')
    ordering = ('-issue_date',)
