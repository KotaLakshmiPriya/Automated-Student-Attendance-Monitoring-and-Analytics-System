import cv2
import os
import numpy as np
from PIL import Image
from django.conf import settings
from .models import StudentFaceData

def train_student_faces():
    """
    Reads uploaded images from the database, 
    trains the LBPH Face Recognizer, and saves the trainer.yml file.
    """
    # Initialize the LBPH Face Recognizer
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    face_samples = []
    ids = []

    # Get all face data from the database
    face_data = StudentFaceData.objects.all()

    for data in face_data:
        # Open image and convert to grayscale
        img_path = data.image.path
        PIL_img = Image.open(img_path).convert('L') 
        img_numpy = np.array(PIL_img, 'uint8')

        # Get Student ID (We use the database ID of the user)
        student_id = data.student.id

        # Detect face in the sample to ensure we only train on faces
        faces = detector.detectMultiScale(img_numpy)

        for (x, y, w, h) in faces:
            face_samples.append(img_numpy[y:y+h, x:x+w])
            ids.append(student_id)

    # Train the model and save it
    if len(face_samples) > 0:
        recognizer.train(face_samples, np.array(ids))
        
        # Ensure the directory exists
        trainer_path = os.path.join(settings.BASE_DIR, 'opencv_files')
        if not os.path.exists(trainer_path):
            os.makedirs(trainer_path)
            
        recognizer.write(os.path.join(trainer_path, 'trainer.yml'))
        return True
    return False