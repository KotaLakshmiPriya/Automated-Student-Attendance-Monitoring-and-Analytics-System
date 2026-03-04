import random
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count, Q

# Local App Imports
from .models import EmailOTP
from management.models import Department, Subject, Timetable
from attendance.models import AttendanceRecord

User = get_user_model()


# =========================
# AUTH VIEWS
# =========================

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = authenticate(request, email=email, password=password)

        if user:
            if not user.is_active:
                messages.error(request, 'Please verify your email/OTP first.')
                return render(request, 'accounts/login.html')

            login(request, user)
            user.login_count += 1
            user.save()

            # Role-based redirect
            if user.role == User.ADMIN:
                return redirect('accounts:admin_dashboard')
            elif user.role == User.FACULTY:
                return redirect('accounts:faculty_dashboard')
            else:
                return redirect('accounts:student_dashboard')
        else:
            messages.error(request, 'Invalid credentials.')

    return render(request, 'accounts/login.html')


def landing_view(request):
    """Public landing page"""
    return render(request, 'landing.html')


def signup_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')
        user_id = request.POST.get('user_id_code')

        # ✅ Existing user check
        if User.objects.filter(email=email).exists():
            messages.info(request, 'Account exists. Please login.')
            return redirect('accounts:login')  # FIXED

        # ✅ Create inactive user
        user = User.objects.create_user(
            email=email,
            password=password,
            role=role,
            user_id_code=user_id,
            is_active=False
        )

        # ✅ Generate OTP
        otp = str(random.randint(100000, 999999))
        EmailOTP.objects.update_or_create(user=user, defaults={'otp': otp})

        # ✅ Send email safely
        try:
            send_mail(
                'Verify your Account - Smart Attendance',
                f'Your OTP code is: {otp}. Valid for 10 mins.',
                settings.EMAIL_HOST_USER,
                [email],
                fail_silently=False,
            )

            request.session['verify_user'] = user.id
            return redirect('accounts:verify_otp')  # FIXED

        except Exception:
            messages.error(request, 'SMTP Error. Check email settings.')
            return redirect('accounts:signup')  # FIXED

    return render(request, 'accounts/signup.html')


def verify_otp_view(request):
    user_id = request.session.get('verify_user')

    if not user_id:
        return redirect('accounts:signup')  # FIXED

    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        otp_obj = EmailOTP.objects.filter(user=user).first()

        if otp_obj and not otp_obj.is_expired() and entered_otp == otp_obj.otp:
            user.is_active = True
            user.is_verified = True
            user.save()

            otp_obj.delete()
            request.session.pop('verify_user', None)

            return render(request, 'accounts/verify_success.html')

        messages.error(request, 'Invalid or expired OTP.')

    return render(request, 'accounts/verify_otp.html')


def logout_view(request):
    logout(request)
    return redirect('accounts:login')


# =========================
# DASHBOARDS
# =========================

@login_required
def admin_dashboard(request):
    if request.user.role != User.ADMIN:
        return redirect('accounts:login')

    total_students = User.objects.filter(role=User.STUDENT).count()
    total_faculty = User.objects.filter(role=User.FACULTY).count()
    total_depts = Department.objects.count()

    total_logs = AttendanceRecord.objects.count()
    present_logs = AttendanceRecord.objects.filter(is_present=True).count()
    avg_attendance = round((present_logs / total_logs * 100), 1) if total_logs > 0 else 0

    context = {
        'total_students': total_students,
        'total_faculty': total_faculty,
        'total_depts': total_depts,
        'avg_attendance': avg_attendance,
        'recent_logs': AttendanceRecord.objects.all().order_by('-marked_at')[:5],
    }
    return render(request, 'accounts/admin_dashboard.html', context)


@login_required
def faculty_dashboard(request):
    if request.user.role != User.FACULTY:
        return redirect('accounts:login')

    assigned_slots = Timetable.objects.filter(faculty=request.user)

    recent_sessions = AttendanceRecord.objects.filter(
        subject__in=assigned_slots.values('subject')
    ).values(
        'date',
        'subject__name',
        'section__section_name',
        'section__year'
    ).annotate(
        present_count=Count('id', filter=Q(is_present=True))
    ).order_by('-date')[:5]

    context = {
        'assigned_slots': assigned_slots,
        'recent_sessions': recent_sessions,
        'today': timezone.now().date(),
    }
    return render(request, 'accounts/faculty_dashboard.html', context)


@login_required
def student_dashboard(request):
    if request.user.role != User.STUDENT:
        return redirect('accounts:login')

    logs = AttendanceRecord.objects.filter(student=request.user)
    total_records = logs.count()
    present_records = logs.filter(is_present=True).count()

    overall_percentage = round(
        (present_records / total_records * 100), 1
    ) if total_records > 0 else 0

    recent_activity = logs.order_by('-date')[:5]

    context = {
        'overall_percentage': overall_percentage,
        'present_count': present_records,
        'total_count': total_records,
        'recent_activity': recent_activity,
        'has_face_data': request.user.has_face_data,
    }
    return render(request, 'accounts/student_dashboard.html', context)