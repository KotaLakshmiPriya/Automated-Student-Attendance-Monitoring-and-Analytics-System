from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model
from .models import Department, Subject, Section, Timetable

User = get_user_model()

# --- FACULTY CRUD ---
@login_required
def faculty_management(request):
    if request.user.role != 'admin': return redirect('accounts:login')
    faculties = User.objects.filter(role='faculty')
    return render(request, 'management/faculty_list.html', {'faculties': faculties})

@login_required
def add_faculty(request):
    if request.user.role != 'admin': return redirect('accounts:login')
    if request.method == "POST":
        email = request.POST.get('email')
        fid = request.POST.get('faculty_id')
        User.objects.create_user(
            email=email, password=f"{fid}@123", role='faculty',
            user_id_code=fid, first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'), is_active=True, is_verified=True
        )
        messages.success(request, "Faculty added successfully!")
        return redirect('management:faculty_management')
    return render(request, 'management/add_faculty.html')

@login_required
def delete_faculty(request, pk):
    get_object_or_404(User, pk=pk, role='faculty').delete()
    messages.success(request, "Faculty deleted.")
    return redirect('management:faculty_management')

# --- STUDENT CRUD ---
@login_required
def student_management(request):
    if request.user.role != 'admin': return redirect('accounts:login')
    students = User.objects.filter(role='student')
    return render(request, 'management/student_list.html', {'students': students})

@login_required
def add_student(request):
    if request.user.role != 'admin': return redirect('accounts:login')
    if request.method == "POST":
        sid = request.POST.get('roll_no')
        User.objects.create_user(
            email=request.POST.get('email'), password=f"{sid}@123", role='student',
            user_id_code=sid, first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'), is_active=True, is_verified=True
        )
        messages.success(request, "Student added successfully!")
        return redirect('management:student_management')
    return render(request, 'management/add_student.html')

@login_required
def delete_student(request, pk):
    get_object_or_404(User, pk=pk, role='student').delete()
    messages.success(request, "Student deleted.")
    return redirect('management:student_management')

# --- TIMETABLE CRUD ---
@login_required
def manage_timetable(request):
    if request.user.role != 'admin': return redirect('accounts:login')
    timetables = Timetable.objects.all().order_by('day', 'start_time')
    return render(request, 'management/timetable_list.html', {'timetables': timetables})

@login_required
def add_timetable(request):
    if request.user.role != 'admin': return redirect('accounts:login')
    if request.method == "POST":
        Timetable.objects.create(
            faculty_id=request.POST.get('faculty'),
            subject_id=request.POST.get('subject'),
            section_id=request.POST.get('section'),
            day=request.POST.get('day'),
            start_time=request.POST.get('start_time'),
            end_time=request.POST.get('end_time')
        )
        messages.success(request, "Timetable slot created!")
        return redirect('management:manage_timetable')
    
    context = {
        'faculties': User.objects.filter(role='faculty'),
        'subjects': Subject.objects.all(),
        'sections': Section.objects.all(),
    }
    return render(request, 'management/add_timetable.html', context)

# --- DEPARTMENT CRUD ---
@login_required
def department_list(request):
    """View to list all existing departments"""
    if request.user.role != 'admin': 
        return redirect('accounts:login')
    
    departments = Department.objects.all().order_by('name')
    return render(request, 'management/department_list.html', {'departments': departments})

@login_required
def add_department(request):
    """View to create a new department mapping"""
    if request.user.role != 'admin': 
        return redirect('accounts:login')
        
    if request.method == "POST":
        name = request.POST.get('name')
        code = request.POST.get('code')
        
        # Validation for unique department code
        if Department.objects.filter(code=code).exists():
            messages.error(request, "A department with this code already exists.")
        else:
            Department.objects.create(name=name, code=code)
            messages.success(request, f"Department '{name}' added successfully!")
            return redirect('management:department_list')
            
    return render(request, 'management/add_department.html')

@login_required
def delete_department(request, pk):
    """View to remove a department"""
    if request.user.role == 'admin':
        dept = get_object_or_404(Department, pk=pk)
        dept.delete()
        messages.success(request, "Department removed successfully.")
    return redirect('management:department_list')

def edit_faculty(request, pk):
    faculty = get_object_or_404(User, pk=pk, role='faculty')

    if request.method == "POST":
        faculty.first_name = request.POST.get("first_name")
        faculty.last_name = request.POST.get("last_name")
        faculty.email = request.POST.get("email")
        faculty.user_id_code = request.POST.get("user_id_code")
        faculty.is_verified = True if request.POST.get("is_verified") else False
        faculty.save()
        return redirect("management:faculty_management")

    return render(request, "management/edit_faculty.html", {
        "faculty": faculty
    })