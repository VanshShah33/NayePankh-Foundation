import csv
import datetime
from io import BytesIO
from django.shortcuts import render, redirect
from django.views import View
from django.http import HttpResponse, Http404
from django.db.models import Q, Count, Sum
from django.contrib import messages

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

from reportlab.lib.pagesizes import letter, portrait, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

from volunteers.models import VolunteerProfile
from events.models import Event, EventRegistration
from attendance.models import Attendance
from volunteers.views import AdminRequiredMixin

class ReportDashboardView(AdminRequiredMixin, View):
    template_name = 'reports/report_dashboard.html'

    def get(self, request):
        events = Event.objects.all().order_by('-date')
        volunteers = VolunteerProfile.objects.select_related('user').all().order_by('user__first_name')
        
        context = {
            'events': events,
            'volunteers': volunteers,
            'categories': Event.CATEGORY_CHOICES,
        }
        return render(request, self.template_name, context)

class ExportReportView(AdminRequiredMixin, View):
    def get(self, request):
        report_type = request.GET.get('report_type', 'volunteer') # volunteer, attendance, event
        export_format = request.GET.get('format', 'csv') # csv, excel, pdf
        
        # Filters
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        event_id = request.GET.get('event')
        volunteer_id = request.GET.get('volunteer') # User ID
        attendance_status = request.GET.get('attendance_status')
        
        start_date = None
        end_date = None
        if start_date_str:
            try:
                start_date = datetime.date.fromisoformat(start_date_str)
            except ValueError:
                pass
        if end_date_str:
            try:
                end_date = datetime.date.fromisoformat(end_date_str)
            except ValueError:
                pass

        if report_type == 'volunteer':
            queryset = VolunteerProfile.objects.select_related('user').all()
            if start_date:
                queryset = queryset.filter(created_at__date__gte=start_date)
            if end_date:
                queryset = queryset.filter(created_at__date__lte=end_date)
            if volunteer_id:
                queryset = queryset.filter(user_id=volunteer_id)
            queryset = queryset.order_by('volunteer_id')
            return self.export_volunteers(queryset, export_format)
            
        elif report_type == 'attendance':
            queryset = Attendance.objects.select_related('volunteer', 'event').all()
            if start_date:
                queryset = queryset.filter(date__gte=start_date)
            if end_date:
                queryset = queryset.filter(date__lte=end_date)
            if event_id:
                queryset = queryset.filter(event_id=event_id)
            if volunteer_id:
                queryset = queryset.filter(volunteer_id=volunteer_id)
            if attendance_status:
                queryset = queryset.filter(status=attendance_status)
            queryset = queryset.order_by('-date')
            return self.export_attendance(queryset, export_format)
            
        elif report_type == 'event':
            queryset = Event.objects.all()
            if start_date:
                queryset = queryset.filter(date__gte=start_date)
            if end_date:
                queryset = queryset.filter(date__lte=end_date)
            if event_id:
                queryset = queryset.filter(id=event_id)
            queryset = queryset.order_by('-date')
            return self.export_events(queryset, export_format)
            
        else:
            raise Http404("Unknown report type.")

    # VOLUNTEERS EXPORT
    def export_volunteers(self, queryset, fmt):
        headers = ['Volunteer ID', 'Full Name', 'Email', 'Gender', 'Date of Birth', 'Skills', 'Location', 'Availability', 'Status', 'Date Registered']
        data = []
        for vol in queryset:
            data.append([
                vol.volunteer_id,
                vol.user.get_full_name() or vol.user.username,
                vol.user.email,
                vol.get_gender_display(),
                vol.date_of_birth.isoformat() if vol.date_of_birth else '',
                vol.skills,
                f"{vol.city}, {vol.state}",
                vol.get_availability_display(),
                vol.get_status_display(),
                vol.created_at.date().isoformat()
            ])
            
        if fmt == 'csv':
            return self.response_csv("volunteers_report.csv", headers, data)
        elif fmt == 'excel':
            return self.response_excel("volunteers_report.xlsx", "Volunteers", headers, data)
        elif fmt == 'pdf':
            return self.response_pdf("volunteers_report.pdf", "Volunteer Registration Report", headers, data, [1.0*inch, 1.2*inch, 1.3*inch, 0.6*inch, 0.8*inch, 1.2*inch, 1.0*inch, 0.8*inch, 0.8*inch, 0.8*inch])

    # ATTENDANCE EXPORT
    def export_attendance(self, queryset, fmt):
        headers = ['Date', 'Volunteer Name', 'Volunteer ID', 'Event Name', 'Status', 'Check-In', 'Check-Out', 'Total Hours']
        data = []
        for att in queryset:
            vol_profile = getattr(att.volunteer, 'volunteer_profile', None)
            vol_id = vol_profile.volunteer_id if vol_profile else 'N/A'
            data.append([
                att.date.isoformat(),
                att.volunteer.get_full_name() or att.volunteer.username,
                vol_id,
                att.event.name,
                att.get_status_display(),
                att.check_in_time.strftime('%H:%M:%S') if att.check_in_time else '',
                att.check_out_time.strftime('%H:%M:%S') if att.check_out_time else '',
                float(att.total_hours)
            ])
            
        if fmt == 'csv':
            return self.response_csv("attendance_report.csv", headers, data)
        elif fmt == 'excel':
            return self.response_excel("attendance_report.xlsx", "Attendance Logs", headers, data)
        elif fmt == 'pdf':
            return self.response_pdf("attendance_report.pdf", "Volunteer Attendance Report", headers, data, [0.8*inch, 1.2*inch, 0.9*inch, 1.3*inch, 0.7*inch, 0.8*inch, 0.8*inch, 0.8*inch])

    # EVENTS EXPORT
    def export_events(self, queryset, fmt):
        headers = ['Event ID', 'Event Name', 'Category', 'Date', 'Location', 'Required', 'Registered', 'Status']
        data = []
        for evt in queryset:
            data.append([
                evt.event_id,
                evt.name,
                evt.get_category_display(),
                evt.date.isoformat(),
                evt.location,
                evt.required_volunteers,
                evt.registrations.count(),
                evt.get_status_display()
            ])
            
        if fmt == 'csv':
            return self.response_csv("events_report.csv", headers, data)
        elif fmt == 'excel':
            return self.response_excel("events_report.xlsx", "Events Summary", headers, data)
        elif fmt == 'pdf':
            return self.response_pdf("events_report.pdf", "NayePankh Events Report", headers, data, [1.0*inch, 1.8*inch, 1.2*inch, 0.9*inch, 1.2*inch, 0.8*inch, 0.9*inch, 0.8*inch])

    # CSV RESPONSE HELPER
    def response_csv(self, filename, headers, data):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow(headers)
        for row in data:
            writer.writerow(row)
        return response

    # EXCEL RESPONSE HELPER (openpyxl)
    def response_excel(self, filename, sheet_name, headers, data):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet_name
        
        # Style header
        header_font = Font(name='Arial', size=11, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='0056B3', end_color='0056B3', fill_type='solid') # brand blue
        
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
            
        for row in data:
            ws.append(row)
            
        # Set auto-width
        for col in ws.columns:
            max_len = 0
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            for cell in col:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = max(max_len + 3, 10)
            
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response

    # PDF RESPONSE HELPER (ReportLab Landscape/Portrait Table)
    def response_pdf(self, filename, title_text, headers, data, col_widths):
        buffer = BytesIO()
        # Using letter in landscape to accommodate many columns
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(letter),
            rightMargin=0.25*inch,
            leftMargin=0.25*inch,
            topMargin=0.5*inch,
            bottomMargin=0.5*inch
        )
        
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            textColor=colors.HexColor('#0056b3'),
            spaceAfter=15
        )
        story.append(Paragraph(title_text, title_style))
        
        # Subtitle with Timestamp
        meta_style = ParagraphStyle(
            'ReportMeta',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=10,
            textColor=colors.HexColor('#64748b'),
            spaceAfter=20
        )
        story.append(Paragraph(f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | NayePankh Foundation", meta_style))
        
        # Prep table data
        # ReportLab requires all cell elements to be strings or paragraphs
        table_content = [headers]
        for row in data:
            row_str = []
            for cell in row:
                cell_text = str(cell)
                # Wrap long strings in paragraph so they wrap
                if len(cell_text) > 15:
                    row_str.append(Paragraph(cell_text, ParagraphStyle('Cell', fontName='Helvetica', fontSize=8, leading=10)))
                else:
                    row_str.append(cell_text)
            table_content.append(row_str)
            
        # Draw Table
        table = Table(table_content, colWidths=col_widths)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0056b3')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 9),
            ('FONTSIZE', (0,1), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('TOPPADDING', (0,0), (-1,0), 6),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ]))
        
        story.append(table)
        doc.build(story)
        
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
