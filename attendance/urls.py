from django.urls import path
from .views import MarkAttendanceView, AttendanceDashboardView, QRScanView

app_name = 'attendance'

urlpatterns = [
    path('dashboard/attendance/', AttendanceDashboardView.as_view(), name='attendance_dashboard'),
    path('dashboard/attendance/mark/', MarkAttendanceView.as_view(), name='mark_attendance'),
    path('attendance/scan/<str:event_id>/', QRScanView.as_view(), name='qr_scan'),
]
