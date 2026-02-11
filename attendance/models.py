from django.db import models
from django.conf import settings
from management.models import Subject, Section

class AttendanceRecord(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attendance_logs')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    section = models.ForeignKey(Section, on_delete=models.CASCADE)
    date = models.DateField()
    is_present = models.BooleanField(default=False)
    marked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Prevents duplicate attendance for the same student, subject, and day
        unique_together = ('student', 'subject', 'date')

    def __str__(self):
        return f"{self.student.user_id_code} - {self.subject.code} - {self.date}"

class StudentFaceData(models.Model):
    """Stores references to uploaded face images for Haar Cascade training"""
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='face_dataset/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Face Sample: {self.student.user_id_code}"