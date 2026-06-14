import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.contrib.auth.models import User
from django.db.models import Q, Count

from events.models import Event, EventRegistration
from .models import Attendance
from volunteers.views import AdminRequiredMixin
from dashboard.models import ActivityLog

class MarkAttendanceView(AdminRequiredMixin, View):
    template_name = 'attendance/mark_attendance.html'

    def get(self, request):
        event_id = request.GET.get('event')
        date_str = request.GET.get('date', datetime.date.today().isoformat())
        
        events = Event.objects.filter(status__in=['upcoming', 'ongoing', 'completed'])
        selected_event = None
        assigned_volunteers = []
        existing_attendances = {}
        
        if event_id:
            selected_event = get_object_or_404(Event, pk=event_id)
            # Fetch volunteers assigned to this event
            assigned_registrations = EventRegistration.objects.filter(
                event=selected_event, status__in=['assigned', 'completed']
            ).select_related('volunteer', 'volunteer__volunteer_profile')
            
            assigned_volunteers = [reg.volunteer for reg in assigned_registrations]
            
            # Fetch existing attendance for this date
            try:
                date_val = datetime.date.fromisoformat(date_str)
            except ValueError:
                date_val = datetime.date.today()
                
            attendances = Attendance.objects.filter(event=selected_event, date=date_val)
            existing_attendances = {att.volunteer_id: att for att in attendances}
            
        context = {
            'events': events,
            'selected_event': selected_event,
            'assigned_volunteers': assigned_volunteers,
            'existing_attendances': existing_attendances,
            'date': date_str,
        }
        return render(request, self.template_name, context)

    def post(self, request):
        event_id = request.POST.get('event_id')
        date_str = request.POST.get('date')
        
        event = get_object_or_404(Event, pk=event_id)
        date_val = datetime.date.fromisoformat(date_str)
        
        volunteer_ids = request.POST.getlist('volunteer_ids')
        
        try:
            with transaction.atomic():
                for vol_id in volunteer_ids:
                    status = request.POST.get(f'status_{vol_id}')
                    check_in_str = request.POST.get(f'check_in_{vol_id}')
                    check_out_str = request.POST.get(f'check_out_{vol_id}')
                    
                    attendance, created = Attendance.objects.get_or_create(
                        volunteer_id=vol_id,
                        event=event,
                        date=date_val,
                        defaults={'status': status, 'marked_by': request.user}
                    )
                    
                    attendance.status = status
                    attendance.marked_by = request.user
                    
                    if check_in_str:
                        # Combine date and time
                        try:
                            # Parse format e.g. "14:30"
                            t = datetime.time.fromisoformat(check_in_str)
                            attendance.check_in_time = timezone.make_aware(datetime.datetime.combine(date_val, t))
                        except ValueError:
                            pass
                    else:
                        attendance.check_in_time = None
                        
                    if check_out_str:
                        try:
                            t = datetime.time.fromisoformat(check_out_str)
                            attendance.check_out_time = timezone.make_aware(datetime.datetime.combine(date_val, t))
                        except ValueError:
                            pass
                    else:
                        attendance.check_out_time = None
                        
                    attendance.save()
                    
            ActivityLog.objects.create(
                user=request.user,
                action="Mark Attendance",
                details=f"Bulk marked attendance for event {event.name} on date {date_str}."
            )
            messages.success(request, f"Attendance for event '{event.name}' updated successfully.")
        except Exception as e:
            messages.error(request, f"An error occurred: {e}")
            
        return redirect(f"{request.path}?event={event_id}&date={date_str}")

class AttendanceDashboardView(AdminRequiredMixin, View):
    template_name = 'attendance/attendance_dashboard.html'

    def get(self, request):
        # Stats summary
        today = datetime.date.today()
        daily_attendance = Attendance.objects.filter(date=today)
        present_today = daily_attendance.filter(status='present').count()
        total_marked_today = daily_attendance.count()
        
        # Event wise attendance counts
        event_stats = Attendance.objects.values('event__name').annotate(
            present_count=Count('id', filter=Q(status='present')),
            absent_count=Count('id', filter=Q(status='absent')),
            half_day_count=Count('id', filter=Q(status='half_day'))
        ).order_by('-present_count')[:10]
        
        context = {
            'present_today': present_today,
            'total_marked_today': total_marked_today,
            'event_stats': event_stats,
            'today': today,
        }
        return render(request, self.template_name, context)

class QRScanView(LoginRequiredMixin, View):
    template_name = 'attendance/qr_scan_confirm.html'

    def get(self, request, event_id):
        # Clean event_id from URL
        event = get_object_or_404(Event, event_id=event_id)
        
        # Verify user is a volunteer
        if not hasattr(request.user, 'volunteer_profile'):
            messages.error(request, "Only registered volunteers can scan QR codes to mark attendance.")
            return redirect('dashboard:index')
            
        # Check active status
        if request.user.volunteer_profile.status != 'active':
            messages.error(request, "Your volunteer account is not active.")
            return redirect('dashboard:index')

        # Check if volunteer is registered/assigned to event
        registration = EventRegistration.objects.filter(volunteer=request.user, event=event).first()
        if not registration or registration.status not in ['assigned', 'completed']:
            messages.error(request, "You are not assigned to this event. Please apply and get assigned first.")
            return redirect('events:event_detail', pk=event.pk)

        today = datetime.date.today()
        # Find if attendance already exists for today
        attendance = Attendance.objects.filter(volunteer=request.user, event=event, date=today).first()
        
        action = "check_in"
        if attendance:
            if attendance.check_in_time and attendance.check_out_time:
                action = "already_completed"
            elif attendance.check_in_time:
                action = "check_out"
                
        context = {
            'event': event,
            'action': action,
            'attendance': attendance,
        }
        return render(request, self.template_name, context)

    def post(self, request, event_id):
        event = get_object_or_404(Event, event_id=event_id)
        
        # Verify user is a volunteer
        if not hasattr(request.user, 'volunteer_profile'):
            messages.error(request, "Only registered volunteers can scan QR codes to mark attendance.")
            return redirect('dashboard:index')
            
        # Check active status
        if request.user.volunteer_profile.status != 'active':
            messages.error(request, "Your volunteer account is not active.")
            return redirect('dashboard:index')

        # Check if volunteer is registered/assigned to event
        registration = EventRegistration.objects.filter(volunteer=request.user, event=event).first()
        if not registration or registration.status not in ['assigned', 'completed']:
            messages.error(request, "You are not assigned to this event. Please apply and get assigned first.")
            return redirect('events:event_detail', pk=event.pk)
            
        today = datetime.date.today()
        now = timezone.now()
        
        attendance, created = Attendance.objects.get_or_create(
            volunteer=request.user,
            event=event,
            date=today,
            defaults={'status': 'present', 'is_qr_scanned': True}
        )
        
        if created or not attendance.check_in_time:
            # Mark Check-In
            attendance.check_in_time = now
            attendance.status = 'present'
            attendance.is_qr_scanned = True
            attendance.save()
            messages.success(request, f"Successfully Checked In for '{event.name}' at {now.strftime('%H:%M:%S')}!")
            
            # Send Notification Email
            subject = f"Check-In Confirmed - {event.name}"
            html_message = render_to_string('emails/attendance_confirm.html', {
                'user': request.user,
                'event': event,
                'action': 'checked in',
                'time': now
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                'NayePankh Foundation <no-reply@nayepankh.org>',
                [request.user.email],
                html_message=html_message,
                fail_silently=True
            )
        else:
            # Cooldown check: prevent checking out within 1 minute of checking in
            time_since_checkin = now - attendance.check_in_time
            if time_since_checkin.total_seconds() < 60:
                messages.warning(request, "Please wait at least 1 minute after checking in before checking out.")
                return redirect('attendance:qr_scan', event_id=event_id)
                
            # Mark Check-Out
            attendance.check_out_time = now
            attendance.save()
            
            messages.success(request, f"Successfully Checked Out from '{event.name}'! Total Hours: {attendance.total_hours}.")
            
            # Send Notification Email
            subject = f"Check-Out Confirmed - {event.name}"
            html_message = render_to_string('emails/attendance_confirm.html', {
                'user': request.user,
                'event': event,
                'action': 'checked out',
                'time': now,
                'total_hours': attendance.total_hours
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                'NayePankh Foundation <no-reply@nayepankh.org>',
                [request.user.email],
                html_message=html_message,
                fail_silently=True
            )
            
        return redirect('dashboard:index')
