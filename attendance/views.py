import os
import cv2
from django.conf import settings
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.http import StreamingHttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model

from .models import AttendanceRecord, StudentFaceData
from management.models import Subject, Section

User = get_user_model()


# ============================================================
# OpenCV Camera Processing Class
# ============================================================

class VideoCamera:
    def __init__(self, subject, section):
        self.subject = subject
        self.section = section

        self.video = cv2.VideoCapture(0)

        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )

        self.recognizer = cv2.face.LBPHFaceRecognizer_create()

        trainer_path = os.path.join(settings.BASE_DIR, 'opencv_files', 'trainer.yml')

        if os.path.exists(trainer_path):
            self.recognizer.read(trainer_path)
            self.model_loaded = True
        else:
            self.model_loaded = False

    def __del__(self):
        if self.video.isOpened():
            self.video.release()

    def get_frame(self):
        success, image = self.video.read()
        if not success:
            return None

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            label = "Unknown"

            if self.model_loaded:
                id_num, confidence = self.recognizer.predict(
                    gray[y:y+h, x:x+w]
                )

                # Confidence threshold (lower = better match)
                if confidence < 45:
                    try:
                        student = User.objects.get(id=id_num)
                        label = student.user_id_code

                        record, created = AttendanceRecord.objects.get_or_create(
                            student=student,
                            subject=self.subject,
                            section=self.section,
                            date=timezone.now().date(),
                            defaults={'is_present': True}
                        )

                        if created:
                            from analytics.utils import send_system_notification
                            send_system_notification(
                                student,
                                "Attendance Marked",
                                f"Your attendance for {self.subject.name} has been recorded."
                            )

                    except User.DoesNotExist:
                        label = "Unknown"

            # Draw UI
            cv2.rectangle(image, (x, y), (x+w, y+h), (20, 184, 166), 2)
            cv2.putText(
                image,
                label,
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (30, 58, 138),
                2
            )

        ret, jpeg = cv2.imencode('.jpg', image)
        return jpeg.tobytes()


# ============================================================
# Frame Generator
# ============================================================

def gen(camera):
    while True:
        frame = camera.get_frame()
        if frame is None:
            continue

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n'
        )


# ============================================================
# Student: Upload Face Data
# ============================================================

import os
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

@login_required
def upload_faces_view(request):
    if request.user.role != 'student':
        return redirect('accounts:login')

    if request.method == "POST":
        images = request.FILES.getlist('face_images')
        
        if len(images) < 5:
            messages.error(request, "Please upload at least 5 images for better accuracy.")
            return redirect('attendance:upload_faces')

        # Define path using Student's ID Code
        student_dir = os.path.join(settings.MEDIA_ROOT, 'face_dataset', str(request.user.user_id_code))
        
        if not os.path.exists(student_dir):
            os.makedirs(student_dir)

        # Save images locally for Haar Cascade Training
        for idx, img in enumerate(images):
            ext = os.path.splitext(img.name)[1]
            filename = f"user_{request.user.id}_{idx}{ext}"
            with open(os.path.join(student_dir, filename), 'wb+') as destination:
                for chunk in img.chunks():
                    destination.write(chunk)

        # Update User Model
        request.user.has_face_data = True
        request.user.save()

        messages.success(request, "Face data captured successfully! Your identity is being synced.")
        return redirect('accounts:student_dashboard')

    return render(request, 'attendance/upload_faces.html')


# ============================================================
# Faculty: Select Subject + Section
# ============================================================

@login_required
def take_attendance_view(request):
    if request.user.role != 'faculty':
        return redirect('accounts:login')

    from management.models import Timetable

    assigned_timetable = Timetable.objects.filter(faculty=request.user)

    subjects = Subject.objects.filter(
        id__in=assigned_timetable.values_list('subject', flat=True)
    ).distinct()

    sections = Section.objects.filter(
        id__in=assigned_timetable.values_list('section', flat=True)
    ).distinct()

    if request.method == "POST":
        subject_id = request.POST.get('subject')
        section_id = request.POST.get('section')

        if not subject_id or not section_id:
            messages.error(request, "Please select subject and section.")
            return redirect('attendance:take_attendance')

        return redirect(
            'attendance:video_feed',
            subject_id=subject_id,
            section_id=section_id
        )

    return render(request, 'attendance/take_attendance_form.html', {
        'subjects': subjects,
        'sections': sections
    })


# ============================================================
# Video Feed Streaming View
# ============================================================

@login_required
def video_feed(request, subject_id, section_id):
    subject = get_object_or_404(Subject, id=subject_id)
    section = get_object_or_404(Section, id=section_id)

    camera = VideoCamera(subject=subject, section=section)

    return StreamingHttpResponse(
        gen(camera),
        content_type='multipart/x-mixed-replace; boundary=frame'
    )


# ============================================================
# Admin: Train Face Recognition Model
# ============================================================

@login_required
def train_model_view(request):
    if request.user.role != 'admin':
        return redirect('accounts:login')

    from .recognition_utils import train_student_faces

    success = train_student_faces()

    if success:
        messages.success(
            request,
            "AI Model trained successfully with new student data!"
        )
    else:
        messages.error(
            request,
            "Training failed. Ensure students have uploaded images."
        )

    return redirect('accounts:admin_dashboard')
