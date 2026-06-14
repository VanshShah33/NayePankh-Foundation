from django.urls import path
from .views import (
    EventListView, EventDetailView, EventCreateView, EventUpdateView, EventDeleteView,
    EventApplyView, EventAssignVolunteersView, SubmitFeedbackView, AnnouncementCreateView
)

app_name = 'events'

urlpatterns = [
    # Public URLs
    path('events/', EventListView.as_view(), name='event_list'),
    path('events/<int:pk>/', EventDetailView.as_view(), name='event_detail'),
    path('events/<int:pk>/register/', EventApplyView.as_view(), name='event_register'),
    path('events/<int:pk>/apply/', EventApplyView.as_view(), name='event_apply'), # fallback to support event_apply URL name
    path('events/<int:pk>/feedback/', SubmitFeedbackView.as_view(), name='submit_feedback'),
    
    # Admin URLs under dashboard/events/
    path('dashboard/events/', EventListView.as_view(), name='event_admin_list'),
    path('dashboard/events/create/', EventCreateView.as_view(), name='event_create'),
    path('dashboard/events/<int:pk>/edit/', EventUpdateView.as_view(), name='event_edit'),
    path('dashboard/events/<int:pk>/delete/', EventDeleteView.as_view(), name='event_delete'),
    path('dashboard/events/<int:pk>/registrations/', EventAssignVolunteersView.as_view(), name='event_assign_volunteers'),
    
    # Announcements under dashboard/announcements/
    path('dashboard/announcements/', AnnouncementCreateView.as_view(), name='create_announcement'),
]
