from django.urls import path
from .views import ReportDashboardView, ExportReportView

app_name = 'reports'

urlpatterns = [
    path('', ReportDashboardView.as_view(), name='report_dashboard'),
    path('export/', ExportReportView.as_view(), name='export_report'),
]
