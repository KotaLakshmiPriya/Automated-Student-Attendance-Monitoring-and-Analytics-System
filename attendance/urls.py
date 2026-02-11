from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    # Student Path
    path('upload-faces/', views.upload_faces_view, name='upload_faces'),

    # Faculty Paths
    path('launch-scanner/', views.take_attendance_view, name='take_attendance'),

    path(
        'video-feed/<int:subject_id>/<int:section_id>/',
        views.video_feed,
        name='video_feed'
    ),
]
