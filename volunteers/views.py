import base64
from io import BytesIO
import qrcode
import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.db import transaction

from accounts.models import UserProfile
from .models import VolunteerProfile
from accounts.forms import VolunteerAdminUpdateForm, UserUpdateForm, UserProfileForm, VolunteerProfileForm
from dashboard.models import ActivityLog

class AdminRequiredMixin(UserPassesTestMixin):
    """
    Mixin to restrict access to Super Admins and NGO Admins only.
    """
    def test_func(self):
        return self.request.user.is_authenticated and (
            self.request.user.is_superuser or 
            self.request.user.profile.role in ['super_admin', 'ngo_admin']
        )
    
    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('accounts:login')
        messages.error(self.request, "You do not have permission to access this page.")
        return redirect('dashboard:index')

class SuperAdminRequiredMixin(UserPassesTestMixin):
    """
    Mixin to restrict access to Super Admins only.
    """
    def test_func(self):
        return self.request.user.is_authenticated and (
            self.request.user.is_superuser or 
            self.request.user.profile.role == 'super_admin'
        )
    
    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('accounts:login')
        messages.error(self.request, "Only Super Admins can access this.")
        return redirect('dashboard:index')

class VolunteerListView(AdminRequiredMixin, View):
    template_name = 'volunteers/volunteer_list.html'

    def get(self, request):
        # Query parameters
        search_query = request.GET.get('search', '').strip()
        status_filter = request.GET.get('status', '')
        skills_filter = request.GET.get('skills', '')
        availability_filter = request.GET.get('availability', '')
        sort_by = request.GET.get('sort', '-created_at')

        # Base query
        queryset = VolunteerProfile.objects.select_related('user', 'user__profile').all()

        # Search
        if search_query:
            queryset = queryset.filter(
                Q(volunteer_id__icontains=search_query) |
                Q(user__first_name__icontains=search_query) |
                Q(user__last_name__icontains=search_query) |
                Q(user__email__icontains=search_query) |
                Q(skills__icontains=search_query) |
                Q(city__icontains=search_query)
            )

        # Filters
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if skills_filter:
            queryset = queryset.filter(skills__icontains=skills_filter)
        if availability_filter:
            queryset = queryset.filter(availability=availability_filter)

        # Sorting
        if sort_by in ['user__first_name', '-user__first_name', 'date_of_birth', '-date_of_birth', 'created_at', '-created_at']:
            queryset = queryset.order_by(sort_by)
        else:
            queryset = queryset.order_by('-created_at')

        # Pagination
        paginator = Paginator(queryset, 20)  # 20 volunteers per page
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        # Get unique list of common skills for dropdown filtering (optional helper)
        all_skills = set()
        for skills_str in VolunteerProfile.objects.values_list('skills', flat=True):
            for skill in skills_str.split(','):
                skill_cleaned = skill.strip()
                if skill_cleaned:
                    all_skills.add(skill_cleaned)

        context = {
            'page_obj': page_obj,
            'skills_list': sorted(list(all_skills)),
            'search_query': search_query,
            'status_filter': status_filter,
            'skills_filter': skills_filter,
            'availability_filter': availability_filter,
            'sort_by': sort_by,
        }
        return render(request, self.template_name, context)

class VolunteerDetailView(AdminRequiredMixin, View):
    template_name = 'volunteers/volunteer_detail.html'

    def get(self, request, pk):
        volunteer = get_object_or_404(VolunteerProfile, pk=pk)
        form = VolunteerAdminUpdateForm(instance=volunteer)
        
        # Get assigned events count
        assigned_events_count = volunteer.user.event_registrations.filter(status='assigned').count()
        completed_events_count = volunteer.user.event_registrations.filter(status='completed').count()
        
        context = {
            'volunteer': volunteer,
            'form': form,
            'assigned_events_count': assigned_events_count,
            'completed_events_count': completed_events_count,
        }
        return render(request, self.template_name, context)

    def post(self, request, pk):
        volunteer = get_object_or_404(VolunteerProfile, pk=pk)
        form = VolunteerAdminUpdateForm(request.POST, instance=volunteer)
        
        if form.is_valid():
            old_status = volunteer.status
            new_status = form.cleaned_data['status']
            form.save()
            
            # Log action
            ActivityLog.objects.create(
                user=request.user,
                action="Volunteer Status Update",
                details=f"Updated volunteer {volunteer.volunteer_id} status from {old_status} to {new_status}."
            )
            
            messages.success(request, f"Volunteer status updated successfully to {new_status.title()}.")
        else:
            messages.error(request, "Failed to update volunteer status.")
            
        return redirect('volunteers:volunteer_detail', pk=pk)

class VolunteerDeleteView(AdminRequiredMixin, View):
    def post(self, request, pk):
        volunteer = get_object_or_404(VolunteerProfile, pk=pk)
        user = volunteer.user
        
        # Log action
        ActivityLog.objects.create(
            user=request.user,
            action="Delete Volunteer",
            details=f"Deleted volunteer account {volunteer.volunteer_id} ({user.username})."
        )
        
        user.delete()
        messages.success(request, "Volunteer profile deleted successfully.")
        return redirect('volunteers:volunteer_list')

class VolunteerIDCardView(LoginRequiredMixin, View):
    template_name = 'volunteers/digital_id_card.html'

    def get(self, request, pk=None):
        # If pk is provided and user is admin, allow viewing another user's ID card
        if pk and (request.user.is_superuser or request.user.profile.role in ['super_admin', 'ngo_admin']):
            volunteer = get_object_or_404(VolunteerProfile, pk=pk)
        else:
            # Otherwise, show current logged in volunteer's ID card
            if not hasattr(request.user, 'volunteer_profile'):
                messages.error(request, "Only registered volunteers have Digital ID Cards.")
                return redirect('dashboard:index')
            volunteer = request.user.volunteer_profile

        # Generate QR Code dynamically
        qr_content = f"NayePankh Volunteer\nID: {volunteer.volunteer_id}\nName: {volunteer.user.get_full_name()}\nStatus: {volunteer.status.upper()}"
        qr = qrcode.QRCode(version=1, box_size=5, border=2)
        qr.add_data(qr_content)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        qr_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

        context = {
            'volunteer': volunteer,
            'qr_base64': qr_base64
        }
        return render(request, self.template_name, context)

class ApproveVolunteerQuickView(AdminRequiredMixin, View):
    def post(self, request, pk):
        volunteer = get_object_or_404(VolunteerProfile, pk=pk)
        action = request.POST.get('action', 'approve')
        
        if action == 'approve':
            volunteer.status = 'active'
            volunteer.save()
            
            # Log action
            ActivityLog.objects.create(
                user=request.user,
                action="Volunteer Approved",
                details=f"Approved volunteer {volunteer.volunteer_id}."
            )
            
            # Send approval email
            from django.core.mail import send_mail
            from django.template.loader import render_to_string
            from django.utils.html import strip_tags
            
            try:
                subject = "Volunteer Account Approved - NayePankh Foundation"
                html_message = render_to_string('emails/volunteer_approved.html', {
                    'user': volunteer.user
                })
                plain_message = strip_tags(html_message)
                send_mail(
                    subject,
                    plain_message,
                    'NayePankh Foundation <no-reply@nayepankh.org>',
                    [volunteer.user.email],
                    html_message=html_message,
                    fail_silently=True
                )
            except Exception:
                pass
                
            messages.success(request, f"Volunteer {volunteer.user.get_full_name()} has been approved and activated.")
        else:
            volunteer.status = 'inactive'
            volunteer.save()
            
            # Log action
            ActivityLog.objects.create(
                user=request.user,
                action="Volunteer Deactivated",
                details=f"Deactivated volunteer {volunteer.volunteer_id}."
            )
            
            messages.warning(request, f"Volunteer {volunteer.user.get_full_name()} has been deactivated.")
            
        next_url = request.GET.get('next', 'dashboard:index')
        return redirect(next_url)

class RejectVolunteerQuickView(AdminRequiredMixin, View):
    def post(self, request, pk):
        volunteer = get_object_or_404(VolunteerProfile, pk=pk)
        volunteer.status = 'inactive'
        volunteer.save()
        
        # Log action
        ActivityLog.objects.create(
            user=request.user,
            action="Volunteer Deactivated",
            details=f"Deactivated volunteer {volunteer.volunteer_id}."
        )
        
        messages.warning(request, f"Volunteer {volunteer.user.get_full_name()} has been deactivated/rejected.")
        next_url = request.GET.get('next', 'dashboard:index')
        return redirect(next_url)

class VolunteerProfileView(LoginRequiredMixin, View):
    template_name = 'volunteers/my_profile.html'

    def get(self, request):
        if not hasattr(request.user, 'volunteer_profile'):
            messages.error(request, "Only registered volunteers have profiles.")
            return redirect('dashboard:index')
            
        volunteer = request.user.volunteer_profile
        user = request.user
        
        # Profile completion percentage calculation
        total_fields = 18
        filled_fields = 0
        
        if user.first_name: filled_fields += 1
        if user.last_name: filled_fields += 1
        if user.email: filled_fields += 1
        if user.profile.phone_number: filled_fields += 1
        if user.profile.profile_photo: filled_fields += 1
        
        vol = volunteer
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
        
        context = {
            'volunteer': volunteer,
            'completion_pct': completion_pct,
        }
        return render(request, self.template_name, context)

class VolunteerProfileEditView(LoginRequiredMixin, View):
    template_name = 'volunteers/my_profile_edit.html'

    def get(self, request):
        if not hasattr(request.user, 'volunteer_profile'):
            messages.error(request, "Only registered volunteers have profiles.")
            return redirect('dashboard:index')
            
        volunteer = request.user.volunteer_profile
        user = request.user
        
        user_form = UserUpdateForm(instance=user)
        user_profile_form = UserProfileForm(instance=user.profile)
        volunteer_form = VolunteerProfileForm(instance=volunteer)
        
        context = {
            'user_form': user_form,
            'user_profile_form': user_profile_form,
            'volunteer_form': volunteer_form,
            'volunteer': volunteer,
        }
        return render(request, self.template_name, context)

    def post(self, request):
        if not hasattr(request.user, 'volunteer_profile'):
            messages.error(request, "Only registered volunteers have profiles.")
            return redirect('dashboard:index')
            
        volunteer = request.user.volunteer_profile
        user = request.user
        
        user_form = UserUpdateForm(request.POST, instance=user)
        user_profile_form = UserProfileForm(request.POST, request.FILES, instance=user.profile)
        volunteer_form = VolunteerProfileForm(request.POST, request.FILES, instance=volunteer)
        
        if user_form.is_valid() and user_profile_form.is_valid() and volunteer_form.is_valid():
            with transaction.atomic():
                user_form.save()
                user_profile_form.save()
                volunteer_form.save()
                
            ActivityLog.objects.create(
                user=request.user,
                action="Edit Profile",
                details=f"Volunteer {volunteer.volunteer_id} updated their profile details."
            )
            messages.success(request, "Your profile has been updated successfully!")
            return redirect('volunteers:my_profile')
        else:
            messages.error(request, "Failed to update profile. Please correct the errors.")
            
        context = {
            'user_form': user_form,
            'user_profile_form': user_profile_form,
            'volunteer_form': volunteer_form,
            'volunteer': volunteer,
        }
        return render(request, self.template_name, context)


