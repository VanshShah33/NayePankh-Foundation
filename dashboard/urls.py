from django.urls import path
from .views import (
    HomeView, AboutView, ContactView, IndexDashboardView, 
    ChartDataView, ActivityLogsListView, ContactMessagesListView,
    SystemSettingsView, UserRoleManageView
)

app_name = 'dashboard'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('about/', AboutView.as_view(), name='about'),
    path('contact/', ContactView.as_view(), name='contact'),
    path('dashboard/', IndexDashboardView.as_view(), name='index'),
    path('dashboard/chart-data/', ChartDataView.as_view(), name='chart_data'),
    path('dashboard/activity-logs/', ActivityLogsListView.as_view(), name='activity_logs'),
    path('dashboard/contact-messages/', ContactMessagesListView.as_view(), name='contact_messages'),
    path('dashboard/system-settings/', SystemSettingsView.as_view(), name='system_settings'),
    path('dashboard/user-role-manage/', UserRoleManageView.as_view(), name='user_role_manage'),
]
