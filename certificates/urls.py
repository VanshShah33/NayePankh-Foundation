from django.urls import path
from .views import (
    GenerateCertificateView, VerifyCertificateView, DownloadCertificateView,
    CertificateListView, BulkCertificateView
)

app_name = 'certificates'

urlpatterns = [
    # Public URLs
    path('certificates/verify/', VerifyCertificateView.as_view(), name='verify_certificate'),
    path('certificates/<int:pk>/download/', DownloadCertificateView.as_view(), name='download_certificate'),
    
    # Admin URLs
    path('dashboard/certificates/', CertificateListView.as_view(), name='certificate_list'),
    path('dashboard/certificates/issue/', GenerateCertificateView.as_view(), name='generate_certificate'),
    path('dashboard/certificates/bulk/', BulkCertificateView.as_view(), name='bulk_certificate'),
]
