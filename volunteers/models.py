import datetime
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

def validate_file_size(value):
    # Check that file size does not exceed 5MB
    limit = 5 * 1024 * 1024
    if value.size > limit:
        raise ValidationError('File size cannot exceed 5MB.')

def validate_resume_extension(value):
    # Check that file is PDF or DOCX
    import os
    ext = os.path.splitext(value.name)[1]
    valid_extensions = ['.pdf', '.docx', '.doc']
    if not ext.lower() in valid_extensions:
        raise ValidationError('Only PDF and DOC/DOCX files are supported.')

class VolunteerProfile(models.Model):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )
    
    AVAILABILITY_CHOICES = (
        ('weekdays', 'Weekdays'),
        ('weekends', 'Weekends'),
        ('flexible', 'Flexible/Both'),
    )
    
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('pending', 'Pending Approval'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='volunteer_profile')
    volunteer_id = models.CharField(max_length=20, unique=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    date_of_birth = models.DateField()
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    education = models.CharField(max_length=100)
    occupation = models.CharField(max_length=100)
    skills = models.TextField(help_text="Enter skills separated by commas, e.g. Teaching, Design, Social Media")
    interests = models.TextField(help_text="Enter your interests, e.g. Education, Environment, Health")
    availability = models.CharField(max_length=20, choices=AVAILABILITY_CHOICES, default='flexible')
    emergency_contact_name = models.CharField(max_length=100)
    emergency_contact_number = models.CharField(max_length=15)
    resume = models.FileField(
        upload_to='resumes/', 
        validators=[validate_file_size, validate_resume_extension],
        blank=True, 
        null=True
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def total_attended_events(self):
        from attendance.models import Attendance
        return Attendance.objects.filter(volunteer=self.user, status='present').count()

    @property
    def total_hours(self):
        from attendance.models import Attendance
        return float(Attendance.objects.filter(volunteer=self.user, status='present').aggregate(sum_hours=models.Sum('total_hours'))['sum_hours'] or 0.0)

    @property
    def completed_events_count(self):
        from events.models import EventRegistration
        return EventRegistration.objects.filter(volunteer=self.user, status='completed').count()

    @property
    def attendance_rate(self):
        from attendance.models import Attendance
        total = Attendance.objects.filter(volunteer=self.user).count()
        if total == 0:
            return 100.0
        present = Attendance.objects.filter(volunteer=self.user, status='present').count()
        return round((present / total) * 100, 1)

    @property
    def reputation_points(self):
        from attendance.models import Attendance
        from events.models import EventRegistration
        
        present_count = Attendance.objects.filter(volunteer=self.user, status='present').count()
        absent_count = Attendance.objects.filter(volunteer=self.user, status='absent').count()
        completed_reg = EventRegistration.objects.filter(volunteer=self.user, status='completed').count()
        
        points = (present_count * 50) + (int(self.total_hours) * 10) + (completed_reg * 100) - (absent_count * 30)
        return max(points, 0)

    @property
    def reputation_score(self):
        return self.attendance_rate

    @property
    def reputation_tier(self):
        points = self.reputation_points
        if points >= 3000:
            return 'Platinum'
        elif points >= 1500:
            return 'Gold'
        elif points >= 500:
            return 'Silver'
        else:
            return 'Bronze'

    @property
    def reputation_tier_color(self):
        tier = self.reputation_tier
        if tier == 'Platinum':
            return '#06b6d4' # Cyan-500
        elif tier == 'Gold':
            return '#f59e0b' # Amber-500
        elif tier == 'Silver':
            return '#64748b' # Slate-500
        else:
            return '#b45309' # Amber-700 / Bronze
            
    @property
    def achievement_badges(self):
        badges = []
        points = self.reputation_points
        hours = self.total_hours
        completed = self.completed_events_count
        
        if completed >= 1:
            badges.append({
                'name': 'First Milestone',
                'description': 'Completed first volunteer campaign',
                'icon': 'fa-seedling',
                'color': 'text-success bg-success-subtle border-success-subtle'
            })
        if completed >= 5:
            badges.append({
                'name': 'Active Pillar',
                'description': 'Completed 5+ volunteer campaigns',
                'icon': 'fa-fire',
                'color': 'text-danger bg-danger-subtle border-danger-subtle'
            })
        if hours >= 20:
            badges.append({
                'name': 'Dedicated Server',
                'description': 'Logged 20+ hours of service',
                'icon': 'fa-hourglass-half',
                'color': 'text-info bg-info-subtle border-info-subtle'
            })
        if self.attendance_rate >= 95 and completed >= 3:
            badges.append({
                'name': 'Flawless Record',
                'description': 'Maintained 95%+ attendance rate',
                'icon': 'fa-award',
                'color': 'text-warning bg-warning-subtle border-warning-subtle'
            })
        if points >= 1000:
            badges.append({
                'name': 'NayePankh Champion',
                'description': 'Reached over 1000 Reputation Points',
                'icon': 'fa-crown',
                'color': 'text-primary bg-primary-subtle border-primary-subtle'
            })
            
        if not badges:
            badges.append({
                'name': 'New Wings',
                'description': 'Welcome to NayePankh Foundation!',
                'icon': 'fa-dove',
                'color': 'text-muted bg-light border-light'
            })
        return badges

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.volunteer_id})"

    def save(self, *args, **kwargs):
        if not self.volunteer_id:
            year = datetime.datetime.now().year
            last_profile = VolunteerProfile.objects.filter(volunteer_id__startswith=f'NP-VOL-{year}-').order_by('-volunteer_id').first()
            if last_profile:
                try:
                    last_num = int(last_profile.volunteer_id.split('-')[-1])
                    new_num = last_num + 1
                except ValueError:
                    new_num = 1
            else:
                new_num = 1
            self.volunteer_id = f'NP-VOL-{year}-{new_num:05d}'
        super().save(*args, **kwargs)
        
        # Ensure user's profile role is volunteer
        if hasattr(self.user, 'profile'):
            if self.user.profile.role != 'volunteer' and not self.user.is_superuser:
                self.user.profile.role = 'volunteer'
                self.user.profile.save()
