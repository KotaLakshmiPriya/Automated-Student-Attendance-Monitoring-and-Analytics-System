from django.urls import path
from . import views

app_name = 'management'

urlpatterns = [
    # Faculty Paths
    path('faculty/', views.faculty_management, name='faculty_management'),
    path('faculty/add/', views.add_faculty, name='add_faculty'),
    path('faculty/delete/<int:pk>/', views.delete_faculty, name='delete_faculty'),
    path('faculty/<int:pk>/edit/', views.edit_faculty, name='edit_faculty'),

    
    # Student Paths
    path('students/', views.student_management, name='student_management'),
    path('students/add/', views.add_student, name='add_student'),
    path('students/delete/<int:pk>/', views.delete_student, name='delete_student'),
    
    # Timetable Paths
    path('timetable/', views.manage_timetable, name='manage_timetable'),
    path('timetable/add/', views.add_timetable, name='add_timetable'),
    
    # Department Paths (New & Updated)
    path('departments/', views.department_list, name='department_list'),
    path('department/add/', views.add_department, name='add_department'),
    path('department/delete/<int:pk>/', views.delete_department, name='delete_department'),
]