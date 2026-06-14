from django.urls import path
from .views import (
    VolunteerListView, VolunteerDetailView, VolunteerDeleteView, VolunteerIDCardView,
    ApproveVolunteerQuickView, RejectVolunteerQuickView, VolunteerProfileView, VolunteerProfileEditView
)

app_name = 'volunteers'

urlpatterns = [
    # Admin URLs
    path('dashboard/volunteers/', VolunteerListView.as_view(), name='volunteer_list'),
    path('dashboard/volunteers/<int:pk>/', VolunteerDetailView.as_view(), name='volunteer_detail'),
    path('dashboard/volunteers/<int:pk>/delete/', VolunteerDeleteView.as_view(), name='volunteer_delete'),
    path('dashboard/volunteers/<int:pk>/id-card/', VolunteerIDCardView.as_view(), name='volunteer_id_card'),
    path('dashboard/volunteers/<int:pk>/approve/', ApproveVolunteerQuickView.as_view(), name='approve_volunteer_quick'),
    path('dashboard/volunteers/<int:pk>/reject/', RejectVolunteerQuickView.as_view(), name='reject_volunteer_quick'),
    
    # Volunteer personal URLs
    path('dashboard/profile/', VolunteerProfileView.as_view(), name='my_profile'),
    path('dashboard/profile/edit/', VolunteerProfileEditView.as_view(), name='my_profile_edit'),
    path('dashboard/volunteers/id-card/', VolunteerIDCardView.as_view(), name='my_id_card'),
]
