import datetime
import qrcode
from io import BytesIO
from django.db import models
from django.contrib.auth.models import User
from django.core.files.base import ContentFile

class Event(models.Model):
    CATEGORY_CHOICES = (
        ('education', 'Education Drive'),
        ('food', 'Food Distribution'),
        ('tree', 'Tree Plantation'),
        ('health', 'Health Camp'),
        ('women', 'Women Empowerment'),
        ('blood', 'Blood Donation'),
        ('awareness', 'Awareness Campaign'),
        ('other', 'Other'),
    )
    
    STATUS_CHOICES = (
        ('upcoming', 'Upcoming'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    
    event_id = models.CharField(max_length=20, unique=True, blank=True)
    name = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='other')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=150)
    address = models.TextField()
    required_volunteers = models.PositiveIntegerField(default=5)
    banner = models.ImageField(upload_to='event_banners/', blank=True, null=True)
    organizer_name = models.CharField(max_length=100, default='NayePankh Foundation')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='upcoming')
    qr_code_image = models.ImageField(upload_to='event_qrs/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.event_id})"

    def save(self, *args, **kwargs):
        # Generate Event ID if not present
        if not self.event_id:
            year = datetime.datetime.now().year
            last_event = Event.objects.filter(event_id__startswith=f'NP-EVT-{year}-').order_by('-event_id').first()
            if last_event:
                try:
                    last_num = int(last_event.event_id.split('-')[-1])
                    new_num = last_num + 1
                except ValueError:
                    new_num = 1
            else:
                new_num = 1
            self.event_id = f'NP-EVT-{year}-{new_num:05d}'
            
        # Generate QR Code for attendance check-in URL path
        if not self.qr_code_image:
            qr = qrcode.QRCode(version=1, box_size=10, border=4)
            # Route to verification/check-in page
            qr.add_data(f"/attendance/scan/{self.event_id}/")
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            self.qr_code_image.save(f"qr_{self.event_id}.png", ContentFile(buffer.getvalue()), save=False)
            
        super().save(*args, **kwargs)

class EventRegistration(models.Model):
    REG_STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('assigned', 'Assigned'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected/Cancelled'),
    )
    
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_registrations')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    status = models.CharField(max_length=20, choices=REG_STATUS_CHOICES, default='pending')
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('volunteer', 'event')

    def __str__(self):
        return f"{self.volunteer.username} registered for {self.event.name}"

class EventFeedback(models.Model):
    registration = models.OneToOneField(EventRegistration, on_delete=models.CASCADE, related_name='feedback')
    rating = models.PositiveSmallIntegerField(default=5) # 1 to 5 stars
    review = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback for {self.registration.event.name} by {self.registration.volunteer.username}"

class Announcement(models.Model):
    AUDIENCE_CHOICES = (
        ('all', 'All Users'),
        ('volunteers', 'Volunteers Only'),
        ('admins', 'Admins Only'),
    )
    title = models.CharField(max_length=200)
    content = models.TextField()
    target_audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default='all')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
