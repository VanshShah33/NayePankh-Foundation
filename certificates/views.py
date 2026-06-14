import datetime
import qrcode
from io import BytesIO
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.http import HttpResponse, Http404
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.urls import reverse
from django.db.models import Q
from django.core.paginator import Paginator
from django.contrib.auth.models import User

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

from .models import Certificate
from events.models import Event, EventRegistration
from volunteers.models import VolunteerProfile
from volunteers.views import AdminRequiredMixin
from dashboard.models import ActivityLog

def create_and_generate_certificate(request, event, volunteer_user, registration):
    # Get total hours from attendance
    attendances = event.attendances.filter(volunteer=volunteer_user, status='present')
    total_hours = sum(att.total_hours for att in attendances)
    if total_hours == 0:
        total_hours = 4.0 # default fallback
        
    # Check if already generated
    existing = Certificate.objects.filter(event=event, volunteer=volunteer_user).first()
    if existing:
        return existing
        
    # 1. Create Certificate Model Instance
    cert = Certificate.objects.create(
        volunteer=volunteer_user,
        event=event,
        total_hours=total_hours
    )
    
    # 2. Generate PDF using ReportLab
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        rightMargin=0.5*inch,
        leftMargin=0.5*inch,
        topMargin=0.5*inch,
        bottomMargin=0.5*inch
    )
    
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CertTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=34,
        textColor=colors.HexColor('#0056b3'), # Brand Blue
        alignment=1, # Center
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'CertSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=16,
        textColor=colors.HexColor('#64748b'),
        alignment=1,
        spaceAfter=20
    )
    
    name_style = ParagraphStyle(
        'CertName',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=26,
        textColor=colors.HexColor('#28a745'), # Brand Green
        alignment=1,
        spaceAfter=20
    )
    
    body_style = ParagraphStyle(
        'CertBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=14,
        leading=20,
        textColor=colors.HexColor('#1e293b'),
        alignment=1,
        spaceAfter=30
    )
    
    # Generate QR code for certificate verification
    verify_url = request.build_absolute_uri(
        reverse('certificates:verify_certificate') + f"?code={cert.verification_code}"
    )
    
    qr = qrcode.QRCode(version=1, box_size=3, border=1)
    qr.add_data(verify_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    
    qr_reportlab = Image(qr_buffer, width=1.2*inch, height=1.2*inch)
    
    # Add elements to PDF story
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph("NAYEPANKH FOUNDATION", ParagraphStyle('NGO', fontName='Helvetica-Bold', fontSize=18, alignment=1, textColor=colors.HexColor('#1e293b'), spaceAfter=5)))
    story.append(Paragraph("CERTIFICATE OF APPRECIATION", title_style))
    story.append(Paragraph("This certificate is proudly presented to", subtitle_style))
    story.append(Paragraph(volunteer_user.get_full_name().upper(), name_style))
    
    body_text = f"for outstanding dedication and service as a Volunteer in the event <b>'{event.name}'</b> organized by NayePankh Foundation on <b>{event.date}</b>.<br/>Total hours contributed: <b>{total_hours} hours</b> of volunteer service."
    story.append(Paragraph(body_text, body_style))
    
    # Footer block (QR Code, Signatures, Cert Info)
    signature_text = "<b>Prashant Shukla</b><br/>Founder, NayePankh Foundation"
    sig_paragraph = Paragraph(signature_text, ParagraphStyle('Sig', fontName='Helvetica', fontSize=11, alignment=1))
    
    cert_info = f"<b>Certificate No:</b> {cert.certificate_number}<br/><b>Date:</b> {cert.issue_date}<br/><b>Verification Code:</b> {cert.verification_code}"
    info_paragraph = Paragraph(cert_info, ParagraphStyle('Info', fontName='Helvetica', fontSize=10, leading=14))
    
    footer_data = [
        [info_paragraph, qr_reportlab, sig_paragraph]
    ]
    
    footer_table = Table(footer_data, colWidths=[3.2*inch, 2.0*inch, 3.2*inch])
    footer_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN', (1,0), (1,0), 'CENTER'),
    ]))
    
    story.append(footer_table)
    
    # Drawing a border canvas function
    def draw_certificate_border(canvas, doc):
        canvas.saveState()
        # Outer boundary
        canvas.setStrokeColor(colors.HexColor('#0056b3'))
        canvas.setLineWidth(5)
        canvas.rect(15, 15, 11*72 - 30, 8.5*72 - 30)
        
        # Inner boundary
        canvas.setStrokeColor(colors.HexColor('#28a745'))
        canvas.setLineWidth(2)
        canvas.rect(22, 22, 11*72 - 44, 8.5*72 - 44)
        canvas.restoreState()
        
    doc.build(story, onFirstPage=draw_certificate_border)
    
    # 3. Save PDF to Certificate Model FileField
    pdf_name = f"certificate_{cert.certificate_number}.pdf"
    cert.pdf_file.save(pdf_name, ContentFile(buffer.getvalue()))
    cert.save()
    
    # 4. Email Certificate to Volunteer
    try:
        email_subject = f"Certificate of Appreciation - {event.name}"
        email_body = f"Dear {volunteer_user.get_full_name()},\n\nThank you for volunteering with us. We appreciate your contribution of {total_hours} hours. Please find your Certificate of Appreciation attached to this email.\n\nYou can also verify your certificate using the verification code: {cert.verification_code} on our portal.\n\nBest regards,\nNayePankh Foundation"
        
        email = EmailMessage(
            email_subject,
            email_body,
            'NayePankh Foundation <no-reply@nayepankh.org>',
            [volunteer_user.email]
        )
        email.attach(pdf_name, buffer.getvalue(), 'application/pdf')
        email.send(fail_silently=True)
    except Exception as email_err:
        pass
        
    ActivityLog.objects.create(
        user=request.user,
        action="Generate Certificate",
        details=f"Generated certificate {cert.certificate_number} for volunteer {volunteer_user.username}."
    )
    return cert

class CertificateListView(AdminRequiredMixin, View):
    template_name = 'certificates/certificate_list.html'

    def get(self, request):
        search_query = request.GET.get('search', '').strip()
        queryset = Certificate.objects.select_related('volunteer', 'event').all()
        
        if search_query:
            queryset = queryset.filter(
                Q(certificate_number__icontains=search_query) |
                Q(volunteer__first_name__icontains=search_query) |
                Q(volunteer__last_name__icontains=search_query) |
                Q(event__name__icontains=search_query)
            )
            
        queryset = queryset.order_by('-issue_date')
        
        # Pagination
        paginator = Paginator(queryset, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        return render(request, self.template_name, {'page_obj': page_obj, 'search_query': search_query})

class GenerateCertificateView(AdminRequiredMixin, View):
    template_name = 'certificates/issue_certificate.html'

    def get(self, request):
        events = Event.objects.all().order_by('-date')
        volunteers = VolunteerProfile.objects.filter(status='active').select_related('user').order_by('user__first_name')
        return render(request, self.template_name, {
            'events': events,
            'volunteers': volunteers
        })

    def post(self, request):
        event_id = request.POST.get('event_id')
        volunteer_id = request.POST.get('volunteer_id') # User ID
        
        referer = request.META.get('HTTP_REFERER', '')
        if 'certificates/issue' in referer:
            default_redirect = redirect('certificates:generate_certificate')
        else:
            default_redirect = redirect('events:event_detail', pk=event_id)
            
        event = get_object_or_404(Event, pk=event_id)
        volunteer_user = get_object_or_404(User, pk=volunteer_id)
        
        registration = EventRegistration.objects.filter(event=event, volunteer=volunteer_user).first()
        if not registration:
            messages.error(request, f"Volunteer {volunteer_user.get_full_name()} is not registered for campaign '{event.name}'.")
            return default_redirect
            
        # Verify status is completed
        if registration.status != 'completed':
            messages.error(request, f"Volunteer {volunteer_user.get_full_name()} must complete the event before generating a certificate.")
            return default_redirect
            
        # Check if already generated
        existing = Certificate.objects.filter(event=event, volunteer=volunteer_user).first()
        if existing:
            messages.warning(request, f"Certificate has already been generated for {volunteer_user.get_full_name()} for this campaign.")
            return default_redirect
            
        try:
            cert = create_and_generate_certificate(request, event, volunteer_user, registration)
            messages.success(request, f"Certificate generated and emailed successfully for {volunteer_user.get_full_name()}!")
            if 'certificates/issue' in referer:
                return redirect('certificates:certificate_list')
        except Exception as e:
            messages.error(request, f"Error generating certificate: {e}")
            
        return default_redirect


class BulkCertificateView(AdminRequiredMixin, View):
    template_name = 'certificates/bulk_certificate.html'

    def get(self, request):
        events = Event.objects.all().order_by('-date')
        selected_event_id = request.GET.get('event')
        volunteers_data = []
        selected_event = None
        
        if selected_event_id:
            selected_event = get_object_or_404(Event, pk=selected_event_id)
            certified_volunteer_ids = Certificate.objects.filter(event=selected_event).values_list('volunteer_id', flat=True)
            registrations = EventRegistration.objects.filter(
                event=selected_event,
                status='completed'
            ).exclude(volunteer_id__in=certified_volunteer_ids).select_related('volunteer', 'volunteer__volunteer_profile')
            volunteers_data = registrations
            
        return render(request, self.template_name, {
            'events': events,
            'selected_event': selected_event,
            'volunteers_data': volunteers_data
        })

    def post(self, request):
        event_id = request.POST.get('event_id')
        volunteer_ids = request.POST.getlist('volunteer_ids')
        
        if not event_id or not volunteer_ids:
            messages.error(request, "Please select an event and at least one volunteer.")
            return redirect('certificates:bulk_certificate')
            
        event = get_object_or_404(Event, pk=event_id)
        success_count = 0
        
        for vol_id in volunteer_ids:
            try:
                volunteer_user = User.objects.get(pk=vol_id)
                registration = EventRegistration.objects.get(event=event, volunteer=volunteer_user)
                if registration.status == 'completed':
                    create_and_generate_certificate(request, event, volunteer_user, registration)
                    success_count += 1
            except Exception as e:
                pass
                
        if success_count > 0:
            messages.success(request, f"Successfully generated and emailed {success_count} certificates.")
        else:
            messages.warning(request, "No certificates were generated.")
            
        return redirect('certificates:certificate_list')

class VerifyCertificateView(View):
    template_name = 'certificates/verify_certificate.html'

    def get(self, request):
        code = request.GET.get('code', '').strip().upper()
        certificate = None
        searched = False
        
        if code:
            searched = True
            certificate = Certificate.objects.filter(
                Q(verification_code=code) | Q(certificate_number=code)
            ).select_related('volunteer', 'event').first()
            
        context = {
            'code': code,
            'certificate': certificate,
            'searched': searched,
        }
        return render(request, self.template_name, context)

class DownloadCertificateView(LoginRequiredMixin, View):
    def get(self, request, pk):
        certificate = get_object_or_404(Certificate, pk=pk)
        
        # Check permissions: only the volunteer or admins can download
        is_admin = request.user.is_superuser or request.user.profile.role in ['super_admin', 'ngo_admin']
        if not is_admin and certificate.volunteer != request.user:
            raise Http404("You do not have permission to download this certificate.")
            
        if not certificate.pdf_file:
            raise Http404("Certificate PDF file is missing.")
            
        response = HttpResponse(certificate.pdf_file, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="certificate_{certificate.certificate_number}.pdf"'
        return response
