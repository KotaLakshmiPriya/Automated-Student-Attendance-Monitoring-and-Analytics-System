from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('student-report/', views.student_report, name='student_report'),
    path('faculty-trends/', views.faculty_analytics, name='faculty_analytics'),
    path('admin-summary/', views.admin_summary, name='admin_summary'),
    path('download-pdf/', views.download_attendance_pdf, name='download_pdf'),
    path('notifications/', views.notifications_list, name='notifications'),
    path('shortage-cases/', views.shortage_cases, name='shortage_cases'),
    path('session/<str:date>/', views.session_detail, name='session_detail'),
]