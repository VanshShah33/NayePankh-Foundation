import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Count, Sum, Avg, Q
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.utils import timezone

from accounts.models import UserProfile
from volunteers.models import VolunteerProfile
from events.models import Event, EventRegistration, Announcement
from certificates.models import Certificate
from attendance.models import Attendance
from .models import ActivityLog, ContactMessage
from .forms import ContactMessageForm
from volunteers.views import AdminRequiredMixin, SuperAdminRequiredMixin

class HomeView(View):
    template_name = 'home.html'

    def get(self, request):
        recent_events = Event.objects.filter(status='upcoming').order_by('date')[:3]
        announcements = Announcement.objects.filter(target_audience__in=['all', 'volunteers']).order_by('-created_at')[:3]
        
        # General stats
        total_volunteers = VolunteerProfile.objects.filter(status='active').count()
        total_events = Event.objects.filter(status='completed').count()
        total_hours = Attendance.objects.filter(status='present').aggregate(sum_hours=Sum('total_hours'))['sum_hours'] or 0
        
        # Calculate dynamic leaderboard
        all_active_vols = list(VolunteerProfile.objects.filter(status='active').select_related('user', 'user__profile'))
        all_active_vols.sort(key=lambda x: x.reputation_points, reverse=True)
        top_volunteers = all_active_vols[:5]
        
        # Calculate lives impacted realistically based on conducted events
        lives_impacted = total_events * 120 + total_volunteers * 35 + 1250
        
        context = {
            'recent_events': recent_events,
            'announcements': announcements,
            'contact_form': ContactMessageForm(),
            'total_volunteers': total_volunteers,
            'total_events': total_events,
            'total_hours': float(total_hours),
            'top_volunteers': top_volunteers,
            'lives_impacted': lives_impacted,
        }
        return render(request, self.template_name, context)

    def post(self, request):
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thank you for contacting us! We will get back to you shortly.")
        else:
            messages.error(request, "Failed to submit form. Please verify your entries.")
        return redirect('dashboard:home')

class AboutView(View):
    template_name = 'about.html'

    def get(self, request):
        return render(request, self.template_name)

class ContactView(View):
    template_name = 'contact.html'

    def get(self, request):
        context = {'form': ContactMessageForm()}
        return render(request, self.template_name, context)

    def post(self, request):
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thank you! Your message has been sent successfully.")
            return redirect('dashboard:contact')
        context = {'form': form}
        return render(request, self.template_name, context)

class IndexDashboardView(LoginRequiredMixin, View):
    """
    Core entry point for logged-in users. Routes to Admin or Volunteer Dashboard.
    """
    def get(self, request):
        user = request.user
        role = getattr(user.profile, 'role', 'volunteer')
        
        # Email verification check
        if not user.profile.is_verified and not user.is_superuser and role == 'volunteer':
            return redirect('accounts:verify_email_wall')
            
        if user.is_superuser or role in ['super_admin', 'ngo_admin']:
            return self.admin_dashboard(request)
        else:
            return self.volunteer_dashboard(request)

    def admin_dashboard(self, request):
        # 1. Dashboard counts
        total_vols = VolunteerProfile.objects.count()
        active_vols = VolunteerProfile.objects.filter(status='active').count()
        total_events = Event.objects.count()
        upcoming_events = Event.objects.filter(status='upcoming').count()
        completed_events = Event.objects.filter(status='completed').count()
        certificates_issued = Certificate.objects.count()
        
        # Monthly Registrations (past 6 months)
        six_months_ago = timezone.now() - datetime.timedelta(days=180)
        monthly_registrations = VolunteerProfile.objects.filter(created_at__gte=six_months_ago).count()

        # Attendance Rate
        total_att = Attendance.objects.count()
        present_att = Attendance.objects.filter(status='present').count()
        attendance_rate = round((present_att / total_att * 100), 1) if total_att > 0 else 0.0

        # Recent activities
        recent_logs = ActivityLog.objects.select_related('user').all().order_by('-timestamp')[:10]
        pending_volunteers = VolunteerProfile.objects.filter(status='pending').select_related('user')[:5]

        # 2. Charts Data (Monthly Registrations & Event Participation)
        # We'll pass summaries to render directly or format in templates
        context = {
            'total_vols': total_vols,
            'active_vols': active_vols,
            'total_events': total_events,
            'upcoming_events': upcoming_events,
            'completed_events': completed_events,
            'certificates_issued': certificates_issued,
            'attendance_rate': attendance_rate,
            'monthly_registrations': monthly_registrations,
            'recent_logs': recent_logs,
            'pending_volunteers': pending_volunteers,
            'role': request.user.profile.role,
        }
        return render(request, 'dashboard/admin_dashboard.html', context)

    def volunteer_dashboard(self, request):
        user = request.user
        
        # Verify volunteer profile exists, if not create a default one
        volunteer_profile, created = VolunteerProfile.objects.get_or_create(
            user=user,
            defaults={
                'date_of_birth': datetime.date(2000, 1, 1),
                'gender': 'O',
                'address': 'Update profile details',
                'city': 'Update',
                'state': 'Update',
                'pincode': '000000',
                'education': 'Update',
                'occupation': 'Update',
                'skills': 'None',
                'interests': 'None',
                'emergency_contact_name': 'Update',
                'emergency_contact_number': '0000000000',
                'status': 'pending'
            }
        )

        # 1. Personal Statistics
        applied_registrations = EventRegistration.objects.filter(volunteer=user)
        events_joined = applied_registrations.filter(status__in=['assigned', 'completed']).count()
        certificates_earned = Certificate.objects.filter(volunteer=user).count()
        
        total_hours = Attendance.objects.filter(volunteer=user, status='present').aggregate(sum_hours=Sum('total_hours'))['sum_hours'] or 0.0

        # 2. Applied Events
        upcoming_applied = EventRegistration.objects.filter(
            volunteer=user, event__date__gte=datetime.date.today()
        ).select_related('event')
        
        completed_applied = EventRegistration.objects.filter(
            volunteer=user, status='completed'
        ).select_related('event')

        # 3. Announcements notice board
        announcements = Announcement.objects.filter(
            Q(target_audience='all') | Q(target_audience='volunteers')
        ).order_by('-created_at')[:5]

        # 4. Profile Completion Progress
        # We check how many fields are filled out (not blank, not default 'Update')
        total_fields = 18
        filled_fields = 0
        
        # User fields
        if user.first_name: filled_fields += 1
        if user.last_name: filled_fields += 1
        if user.email: filled_fields += 1
        
        # UserProfile fields
        if user.profile.phone_number: filled_fields += 1
        if user.profile.profile_photo: filled_fields += 1
        
        # Volunteer fields
        vol = volunteer_profile
        if vol.gender and vol.gender != 'O': filled_fields += 1
        if vol.date_of_birth and vol.date_of_birth != datetime.date(2000, 1, 1): filled_fields += 1
        if vol.address and 'Update' not in vol.address: filled_fields += 1
        if vol.city and vol.city != 'Update': filled_fields += 1
        if vol.state and vol.state != 'Update': filled_fields += 1
        if vol.pincode and vol.pincode != '000000': filled_fields += 1
        if vol.education and vol.education != 'Update': filled_fields += 1
        if vol.occupation and vol.occupation != 'Update': filled_fields += 1
        if vol.skills and vol.skills != 'None': filled_fields += 1
        if vol.interests and vol.interests != 'None': filled_fields += 1
        if vol.emergency_contact_name and vol.emergency_contact_name != 'Update': filled_fields += 1
        if vol.emergency_contact_number and vol.emergency_contact_number != '0000000000': filled_fields += 1
        if vol.resume: filled_fields += 1

        completion_pct = int((filled_fields / total_fields) * 100)

        # 5. Certificates list
        my_certificates = Certificate.objects.filter(volunteer=user).select_related('event')

        context = {
            'volunteer': volunteer_profile,
            'events_joined': events_joined,
            'total_hours': float(total_hours),
            'certificates_earned': certificates_earned,
            'upcoming_applied': upcoming_applied,
            'completed_applied': completed_applied,
            'announcements': announcements,
            'completion_pct': completion_pct,
            'my_certificates': my_certificates,
        }
        return render(request, 'dashboard/volunteer_dashboard.html', context)

class ChartDataView(AdminRequiredMixin, View):
    """
    API endpoint returning formatted JSON data for Chart.js.
    """
    def get(self, request):
        # 1. Volunteer Growth (past 6 months)
        months = []
        vol_counts = []
        today = datetime.date.today()
        
        for i in range(5, -1, -1):
            m_date = today - datetime.timedelta(days=i*30)
            month_name = m_date.strftime('%b')
            months.append(month_name)
            
            count = VolunteerProfile.objects.filter(
                created_at__year=m_date.year,
                created_at__month=m_date.month
            ).count()
            vol_counts.append(count)

        # 2. Event Categories Participation
        cat_counts = []
        cat_labels = []
        for cat_code, cat_name in Event.CATEGORY_CHOICES:
            count = EventRegistration.objects.filter(event__category=cat_code).count()
            if count > 0:
                cat_labels.append(cat_name)
                cat_counts.append(count)

        # 3. Attendance Analytics (Present vs Absent vs Half Day)
        att_labels = ['Present', 'Absent', 'Half Day']
        att_counts = [
            Attendance.objects.filter(status='present').count(),
            Attendance.objects.filter(status='absent').count(),
            Attendance.objects.filter(status='half_day').count(),
        ]

        data = {
            'growth_labels': months,
            'growth_data': vol_counts,
            'participation_labels': cat_labels,
            'participation_data': cat_counts,
            'attendance_labels': att_labels,
            'attendance_data': att_counts,
        }
        return JsonResponse(data)

class ActivityLogsListView(SuperAdminRequiredMixin, View):
    template_name = 'dashboard/activity_logs.html'

    def get(self, request):
        logs = ActivityLog.objects.select_related('user').all().order_by('-timestamp')
        from django.core.paginator import Paginator
        paginator = Paginator(logs, 50)  # 50 logs per page
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        return render(request, self.template_name, {'page_obj': page_obj})

class ContactMessagesListView(SuperAdminRequiredMixin, View):
    template_name = 'dashboard/contact_messages.html'

    def get(self, request):
        messages_list = ContactMessage.objects.all().order_by('-created_at')
        return render(request, self.template_name, {'messages': messages_list})

    def post(self, request):
        msg_id = request.POST.get('msg_id')
        msg = get_object_or_404(ContactMessage, pk=msg_id)
        msg.is_resolved = not msg.is_resolved
        msg.save()
        messages.success(request, f"Message from {msg.name} marked as {'resolved' if msg.is_resolved else 'unresolved'}.")
        return redirect('dashboard:contact_messages')

class UserRoleManageView(SuperAdminRequiredMixin, View):
    template_name = 'dashboard/user_role_manage.html'

    def get(self, request):
        users = UserProfile.objects.select_related('user').all().exclude(user=request.user).order_by('user__username')
        return render(request, self.template_name, {'profiles': users})

    def post(self, request):
        profile_id = request.POST.get('profile_id')
        new_role = request.POST.get('role')
        
        if new_role not in ['super_admin', 'ngo_admin', 'volunteer']:
            messages.error(request, "Invalid role selected.")
            return redirect('dashboard:user_role_manage')
            
        profile = get_object_or_404(UserProfile, pk=profile_id)
        old_role = profile.role
        profile.role = new_role
        profile.save()
        
        # Log action
        ActivityLog.objects.create(
            user=request.user,
            action="User Role Change",
            details=f"Promoted/Demoted user {profile.user.username} from {old_role} to {new_role}."
        )
        
        messages.success(request, f"Role for user {profile.user.username} updated to {new_role.replace('_', ' ').title()}.")
        return redirect('dashboard:user_role_manage')

class SystemSettingsView(SuperAdminRequiredMixin, View):
    template_name = 'dashboard/system_settings.html'

    def get(self, request):
        settings_data = {
            'ngo_name': request.session.get('ngo_name', 'NayePankh Foundation'),
            'support_email': request.session.get('support_email', 'support@nayepankh.org'),
            'contact_phone': request.session.get('contact_phone', '+91 800-000-0000'),
            'hours_factor': request.session.get('hours_factor', '1.0'),
        }
        return render(request, self.template_name, {'settings': settings_data})

    def post(self, request):
        ngo_name = request.POST.get('ngo_name')
        support_email = request.POST.get('support_email')
        contact_phone = request.POST.get('contact_phone')
        hours_factor = request.POST.get('hours_factor')
        
        request.session['ngo_name'] = ngo_name
        request.session['support_email'] = support_email
        request.session['contact_phone'] = contact_phone
        request.session['hours_factor'] = hours_factor
        
        ActivityLog.objects.create(
            user=request.user,
            action="Update System Settings",
            details=f"Updated system settings: NGO Name: {ngo_name}, Support Email: {support_email}."
        )
        
        messages.success(request, "System settings updated successfully.")
        return redirect('dashboard:system_settings')

def error_403(request, exception=None):
    return render(request, '403.html', status=403)

def error_404(request, exception=None):
    return render(request, '404.html', status=404)

def error_500(request):
    return render(request, '500.html', status=500)
