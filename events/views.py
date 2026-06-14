from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Count
from django.urls import reverse
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.core.paginator import Paginator

from .models import Event, EventRegistration, EventFeedback, Announcement
from .forms import EventForm, EventFeedbackForm, AnnouncementForm
from volunteers.models import VolunteerProfile
from volunteers.views import AdminRequiredMixin
from dashboard.models import ActivityLog

class EventListView(View):
    template_name = 'events/event_list.html'

    def get(self, request):
        search_query = request.GET.get('search', '').strip()
        category_filter = request.GET.get('category', '')
        status_filter = request.GET.get('status', '')
        
        queryset = Event.objects.all()
        
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(location__icontains=search_query)
            )
            
        if category_filter:
            queryset = queryset.filter(category=category_filter)
            
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        else:
            # By default show upcoming and ongoing events first, then completed/cancelled
            queryset = queryset.order_by('-date')
            
        # Pagination
        paginator = Paginator(queryset, 12)  # 12 events per page
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
            
        context = {
            'events': page_obj,
            'categories': Event.CATEGORY_CHOICES,
            'search_query': search_query,
            'category_filter': category_filter,
            'status_filter': status_filter,
        }
        return render(request, self.template_name, context)

class EventDetailView(View):
    template_name = 'events/event_detail.html'

    def get(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        
        # Check if volunteer has registered for this event
        has_registered = False
        user_registration = None
        if request.user.is_authenticated:
            user_registration = EventRegistration.objects.filter(volunteer=request.user, event=event).first()
            if user_registration:
                has_registered = True
        
        # Feedback details
        feedbacks = EventFeedback.objects.filter(registration__event=event)
        
        # Recommendations (only for admins)
        recommendations = []
        is_admin = request.user.is_authenticated and (request.user.is_superuser or request.user.profile.role in ['super_admin', 'ngo_admin'])
        
        if is_admin:
            # Run the AI Volunteer Recommendation System algorithm!
            # 1. Get all active volunteers who are NOT currently registered for this event
            registered_user_ids = event.registrations.values_list('volunteer_id', flat=True)
            active_volunteers = VolunteerProfile.objects.filter(status='active').exclude(user_id__in=registered_user_ids)
            
            # 2. Evaluate scores
            is_weekend = event.date.weekday() >= 5  # 5 is Saturday, 6 is Sunday
            event_keywords = (event.name + " " + event.description + " " + event.get_category_display()).lower()
            
            scored_volunteers = []
            for vol in active_volunteers:
                score = 0
                
                # Check Skills match
                vol_skills = [s.strip().lower() for s in vol.skills.split(',') if s.strip()]
                for skill in vol_skills:
                    if skill in event_keywords:
                        score += 40
                        
                # Check Availability match
                if is_weekend and vol.availability in ['weekends', 'flexible']:
                    score += 30
                elif not is_weekend and vol.availability in ['weekdays', 'flexible']:
                    score += 30
                    
                # Check previous participation (completed registrations count)
                completed_count = EventRegistration.objects.filter(volunteer=vol.user, status='completed').count()
                score += min(completed_count * 10, 30) # cap at 30 points
                
                scored_volunteers.append({
                    'profile': vol,
                    'score': score
                })
                
            # Sort by score descending and take top 5
            scored_volunteers.sort(key=lambda x: x['score'], reverse=True)
            recommendations = scored_volunteers[:5]
            
        context = {
            'event': event,
            'has_registered': has_registered,
            'user_registration': user_registration,
            'feedbacks': feedbacks,
            'recommendations': recommendations,
            'is_admin': is_admin,
            'registrations': event.registrations.select_related('volunteer', 'volunteer__volunteer_profile').all() if is_admin else []
        }
        return render(request, self.template_name, context)

class EventCreateView(AdminRequiredMixin, View):
    template_name = 'events/event_form.html'

    def get(self, request):
        form = EventForm()
        return render(request, self.template_name, {'form': form, 'title': 'Create Event'})

    def post(self, request):
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save()
            ActivityLog.objects.create(
                user=request.user,
                action="Create Event",
                details=f"Created event: {event.name} ({event.event_id})."
            )
            messages.success(request, f"Event '{event.name}' has been created successfully!")
            return redirect('events:event_detail', pk=event.pk)
        return render(request, self.template_name, {'form': form, 'title': 'Create Event'})

class EventUpdateView(AdminRequiredMixin, View):
    template_name = 'events/event_form.html'

    def get(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        form = EventForm(instance=event)
        return render(request, self.template_name, {'form': form, 'title': 'Edit Event'})

    def post(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            event = form.save()
            ActivityLog.objects.create(
                user=request.user,
                action="Edit Event",
                details=f"Updated event details for {event.name} ({event.event_id})."
            )
            messages.success(request, f"Event '{event.name}' updated successfully.")
            return redirect('events:event_detail', pk=event.pk)
        return render(request, self.template_name, {'form': form, 'title': 'Edit Event'})

class EventDeleteView(AdminRequiredMixin, View):
    def post(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        ActivityLog.objects.create(
            user=request.user,
            action="Delete Event",
            details=f"Deleted event: {event.name} ({event.event_id})."
        )
        event.delete()
        messages.success(request, "Event deleted successfully.")
        return redirect('events:event_list')

class EventApplyView(LoginRequiredMixin, View):
    def post(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        
        # Check if event is upcoming
        if event.status != 'upcoming':
            messages.error(request, "You can only register for upcoming events.")
            return redirect('events:event_detail', pk=pk)
            
        # Verify user is a volunteer
        if not hasattr(request.user, 'volunteer_profile'):
            messages.error(request, "Only registered volunteers can apply for events.")
            return redirect('events:event_detail', pk=pk)
            
        # Check active status
        if request.user.volunteer_profile.status != 'active':
            messages.error(request, "Your profile must be approved/active to apply for events.")
            return redirect('events:event_detail', pk=pk)

        registration, created = EventRegistration.objects.get_or_create(
            volunteer=request.user,
            event=event,
            defaults={'status': 'pending'}
        )

        if created:
            # Send Email Notification
            subject = f"Event Application Received - {event.name}"
            html_message = render_to_string('emails/event_applied.html', {
                'user': request.user,
                'event': event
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
            
            messages.success(request, "Your application for this event has been submitted! It will be reviewed by an NGO Admin.")
        else:
            messages.warning(request, "You have already applied for this event.")
            
        return redirect('events:event_detail', pk=pk)

class EventAssignVolunteersView(AdminRequiredMixin, View):
    """
    NGO Admin manually assigns/removes a volunteer, or approves their registration.
    """
    def post(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        volunteer_id = request.POST.get('volunteer_id')
        action_type = request.POST.get('action') # 'assign', 'remove', 'approve', 'reject', 'complete'
        
        volunteer_user = get_object_or_404(User, pk=volunteer_id)
        
        if action_type == 'assign':
            reg, created = EventRegistration.objects.get_or_create(
                volunteer=volunteer_user,
                event=event,
                defaults={'status': 'assigned'}
            )
            if not created:
                reg.status = 'assigned'
                reg.save()
            
            # Send Assignment Email
            subject = f"Assigned to Event - {event.name}"
            html_message = render_to_string('emails/event_assigned.html', {
                'user': volunteer_user,
                'event': event
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                'NayePankh Foundation <no-reply@nayepankh.org>',
                [volunteer_user.email],
                html_message=html_message,
                fail_silently=True
            )
            
            ActivityLog.objects.create(
                user=request.user,
                action="Assign Volunteer",
                details=f"Assigned volunteer {volunteer_user.username} to {event.name}."
            )
            messages.success(request, f"Volunteer {volunteer_user.get_full_name()} assigned successfully.")
            
        elif action_type == 'approve':
            reg = get_object_or_404(EventRegistration, volunteer=volunteer_user, event=event)
            reg.status = 'assigned'
            reg.save()
            
            # Send Assignment Email
            subject = f"Application Approved - {event.name}"
            html_message = render_to_string('emails/event_assigned.html', {
                'user': volunteer_user,
                'event': event
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                'NayePankh Foundation <no-reply@nayepankh.org>',
                [volunteer_user.email],
                html_message=html_message,
                fail_silently=True
            )
            
            messages.success(request, f"Application for {volunteer_user.get_full_name()} approved.")
            
        elif action_type == 'reject':
            reg = get_object_or_404(EventRegistration, volunteer=volunteer_user, event=event)
            reg.status = 'rejected'
            reg.save()
            messages.success(request, f"Application for {volunteer_user.get_full_name()} rejected.")
            
        elif action_type == 'remove':
            reg = EventRegistration.objects.filter(volunteer=volunteer_user, event=event).first()
            if reg:
                reg.delete()
            messages.success(request, f"Volunteer {volunteer_user.get_full_name()} removed from event.")
            
        elif action_type == 'complete':
            reg = get_object_or_404(EventRegistration, volunteer=volunteer_user, event=event)
            reg.status = 'completed'
            reg.save()
            messages.success(request, f"Volunteer {volunteer_user.get_full_name()} marked as completed.")
            
        return redirect('events:event_detail', pk=pk)

class SubmitFeedbackView(LoginRequiredMixin, View):
    def post(self, request, pk):
        event = get_object_or_404(Event, pk=pk)
        registration = get_object_or_404(EventRegistration, volunteer=request.user, event=event)
        
        # Check if feedback already exists
        if hasattr(registration, 'feedback'):
            messages.warning(request, "You have already submitted feedback for this event.")
            return redirect('events:event_detail', pk=pk)
            
        form = EventFeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.registration = registration
            feedback.save()
            messages.success(request, "Thank you for your feedback!")
        else:
            messages.error(request, "Failed to submit feedback. Please try again.")
            
        return redirect('events:event_detail', pk=pk)

class AnnouncementCreateView(AdminRequiredMixin, View):
    template_name = 'events/announcement_form.html'

    def get(self, request):
        form = AnnouncementForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.created_by = request.user
            announcement.save()
            
            ActivityLog.objects.create(
                user=request.user,
                action="Post Announcement",
                details=f"Posted notice: '{announcement.title}'."
            )
            
            messages.success(request, "Announcement published successfully.")
            return redirect('dashboard:index')
            
        return render(request, self.template_name, {'form': form})
