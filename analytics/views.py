from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from attendance.models import AttendanceRecord
from management.models import Subject, Department
from django.db.models import Count, Q
from django.contrib.auth import get_user_model
import io
from django.http import FileResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from .models import Notification

User = get_user_model()

@login_required
def download_attendance_pdf(request):
    """Generates a professional academic attendance report for the student"""
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    
    # 1. Document Header
    p.setFont("Helvetica-Bold", 16)
    p.setFillColor(colors.HexColor("#1E3A8A")) # Deep Academic Blue
    p.drawCentredString(300, 750, "SMART ATTENDANCE AI - ACADEMIC REPORT")
    
    # 2. Student Information
    p.setFont("Helvetica", 10)
    p.setFillColor(colors.black)
    p.drawCentredString(300, 735, f"Report Generated for: {request.user.get_full_name()} ({request.user.user_id_code})")
    p.line(50, 725, 550, 725)

    # 3. Table Headers
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, 700, "Date")
    p.drawString(150, 700, "Subject")
    p.drawString(350, 700, "Status")

    # 4. Fetch Logs and Populate Data
    y = 680
    logs = AttendanceRecord.objects.filter(student=request.user).order_by('-date')[:25]
    
    p.setFont("Helvetica", 10)
    for log in logs:
        p.drawString(50, y, str(log.date))
        p.drawString(150, y, log.subject.name)
        status = "PRESENT" if log.is_present else "ABSENT"
        
        # Color coding for status
        if log.is_present:
            p.setFillColor(colors.HexColor("#14B8A6")) # Soft Teal
        else:
            p.setFillColor(colors.red)
            
        p.drawString(350, y, status)
        p.setFillColor(colors.black)
        y -= 20
        
        # Pagination Check
        if y < 50:
            p.showPage()
            y = 750

    # Finalize PDF
    p.showPage()
    p.save()
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f'Attendance_Report_{request.user.user_id_code}.pdf')

@login_required
def student_report(request):
    """Logic for Student's Subject-wise and Monthly Attendance"""
    if request.user.role != 'student':
        return redirect('accounts:login')

    # Get all attendance for this specific student
    logs = AttendanceRecord.objects.filter(student=request.user)
    
    # Subject-wise calculation
    subjects = Subject.objects.all()
    stats = []
    for sub in subjects:
        # Total classes held for this subject
        total_classes = AttendanceRecord.objects.filter(subject=sub).count()
        # Classes attended by this specific student
        attended = logs.filter(subject=sub, is_present=True).count()
        
        percentage = (attended / total_classes * 100) if total_classes > 0 else 0
        
        stats.append({
            'subject': sub.name,
            'attended': attended,
            'total': total_classes,
            'percentage': round(percentage, 2)
        })

    return render(request, 'analytics/student_report.html', {'stats': stats})

@login_required
def faculty_analytics(request):
    if request.user.role != 'faculty':
        return redirect('accounts:login')

    from management.models import Timetable

    # Get subjects assigned to this faculty
    assigned_subjects = Timetable.objects.filter(
        faculty=request.user
    ).values_list('subject', flat=True)

    # Recent session aggregation
    recent_data = (
        AttendanceRecord.objects
        .filter(subject_id__in=assigned_subjects)
        .values('date')
        .annotate(
            present_count=Count('id', filter=Q(is_present=True)),
            total_count=Count('id')
        )
        .order_by('-date')[:10]
    )

    recent_classes = []
    for entry in recent_data:
        percentage = (
            entry['present_count'] / entry['total_count'] * 100
            if entry['total_count'] > 0 else 0
        )

        recent_classes.append({
            'date': entry['date'],
            'present_count': round(percentage, 1),
            'raw_present': entry['present_count'],
            'total': entry['total_count']
        })

    # ================= WATCHLIST LOGIC =================

    students = User.objects.filter(role='student')
    watchlist_count = 0

    for student in students:
        total = AttendanceRecord.objects.filter(
            student=student,
            subject_id__in=assigned_subjects
        ).count()

        present = AttendanceRecord.objects.filter(
            student=student,
            subject_id__in=assigned_subjects,
            is_present=True
        ).count()

        if total > 0:
            percentage = (present / total) * 100
            if percentage < 75:
                watchlist_count += 1

    watchlist_percentage = round(
        (watchlist_count / students.count()) * 100, 1
    ) if students.exists() else 0

    # ================= FINAL CONTEXT =================

    return render(
        request,
        'analytics/faculty_analytics.html',
        {
            'recent_classes': recent_classes,
            'watchlist_count': watchlist_count,
            'watchlist_percentage': watchlist_percentage
        }
    )

@login_required
def shortage_cases(request):
    if request.user.role != 'faculty':
        return redirect('accounts:login')

    from management.models import Timetable

    assigned_subjects = Timetable.objects.filter(
        faculty=request.user
    ).values_list('subject', flat=True)

    students = User.objects.filter(role='student')

    shortage_students = []

    for student in students:
        total = AttendanceRecord.objects.filter(
            student=student,
            subject_id__in=assigned_subjects
        ).count()

        present = AttendanceRecord.objects.filter(
            student=student,
            subject_id__in=assigned_subjects,
            is_present=True
        ).count()

        if total > 0:
            percentage = (present / total) * 100
            if percentage < 75:
                shortage_students.append({
                    'student': student,
                    'percentage': round(percentage, 1),
                    'present': present,
                    'total': total
                })

    return render(
        request,
        'analytics/shortage_cases.html',
        {'shortage_students': shortage_students}
    )

@login_required
def session_detail(request, date):
    if request.user.role != 'faculty':
        return redirect('accounts:login')

    from management.models import Timetable

    assigned_subjects = Timetable.objects.filter(
        faculty=request.user
    ).values_list('subject', flat=True)

    records = AttendanceRecord.objects.filter(
        date=date,
        subject_id__in=assigned_subjects
    ).select_related('student', 'subject')

    return render(
        request,
        'analytics/session_detail.html',
        {
            'records': records,
            'session_date': date
        }
    )

@login_required
def admin_summary(request):
    if request.user.role != 'admin': return redirect('accounts:login')

    # DYNAMIC STATS
    total_students = User.objects.filter(role='student').count()
    total_faculty = User.objects.filter(role='faculty').count()
    
    # CALCULATE DEPT AVERAGES
    depts = Department.objects.all()
    department_stats = []
    for d in depts:
        logs = AttendanceRecord.objects.filter(subject__department=d)
        total = logs.count()
        present = logs.filter(is_present=True).count()
        avg = round((present / total * 100), 1) if total > 0 else 0
        department_stats.append({'name': d.name, 'code': d.code, 'avg': avg})

    context = {
        'total_students': total_students,
        'total_faculty': total_faculty,
        'department_stats': department_stats,
        'avg_attendance': round(
            sum(d['avg'] for d in department_stats) / len(depts),
            3
        ) if depts else 0,

    }
    return render(request, 'analytics/admin_summary.html', context)


@login_required
def notifications_list(request):
    """Shows notifications ONLY for the currently logged-in user."""
    # Fetch notifications for this user, newest first
    user_notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    
    # Mark them as read when the user visits this page
    user_notifications.filter(is_read=False).update(is_read=True)

    return render(request, 'analytics/notifications.html', {
        'notifications': user_notifications
    })