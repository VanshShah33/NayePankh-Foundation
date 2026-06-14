import datetime
import uuid
from django.db import models
from django.contrib.auth.models import User
from events.models import Event

class Certificate(models.Model):
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='certificates')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='certificates')
    certificate_number = models.CharField(max_length=30, unique=True, blank=True)
    verification_code = models.CharField(max_length=20, unique=True, blank=True)
    issue_date = models.DateField(default=datetime.date.today)
    total_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    pdf_file = models.FileField(upload_to='certificates/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.certificate_number} - {self.volunteer.username}"

    def save(self, *args, **kwargs):
        if not self.certificate_number:
            year = datetime.datetime.now().year
            last_cert = Certificate.objects.filter(certificate_number__startswith=f'NP-CERT-{year}-').order_by('-certificate_number').first()
            if last_cert:
                try:
                    last_num = int(last_cert.certificate_number.split('-')[-1])
                    new_num = last_num + 1
                except ValueError:
                    new_num = 1
            else:
                new_num = 1
            self.certificate_number = f'NP-CERT-{year}-{new_num:05d}'
            
        if not self.verification_code:
            self.verification_code = str(uuid.uuid4())[:8].upper()
            
        super().save(*args, **kwargs)
