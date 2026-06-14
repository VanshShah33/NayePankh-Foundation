from django.db import models
from django.contrib.auth.models import User
from events.models import Event

class Attendance(models.Model):
    STATUS_CHOICES = (
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('half_day', 'Half Day'),
    )
    
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='present')
    check_in_time = models.DateTimeField(blank=True, null=True)
    check_out_time = models.DateTimeField(blank=True, null=True)
    total_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    marked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='marked_attendances')
    is_qr_scanned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('volunteer', 'event', 'date')

    def __str__(self):
        return f"{self.volunteer.username} - {self.event.name} - {self.date}"

    def save(self, *args, **kwargs):
        if self.check_in_time and self.check_out_time:
            # Calculate total hours from duration
            diff = self.check_out_time - self.check_in_time
            seconds = diff.total_seconds()
            if seconds > 0:
                self.total_hours = round(seconds / 3600.0, 2)
            else:
                self.total_hours = 0.0
        super().save(*args, **kwargs)
