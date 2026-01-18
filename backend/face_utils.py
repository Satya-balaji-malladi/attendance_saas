try:
    import face_recognition
except ImportError:
    face_recognition = None

try:
    import cv2
except ImportError:
    cv2 = None

import numpy as np
import pickle
import os
from datetime import datetime

# Mock Face Recognition for Python 3.14 where dlib fails
if face_recognition is None:
    print("⚠️ WARNING: face_recognition module not found. Running in MOCK mode.")
    class MockFaceRecognition:
        def load_image_file(self, path): return np.zeros((100, 100, 3), dtype=np.uint8)
        def face_locations(self, img): return [(10, 10, 50, 50)]
        def face_encodings(self, img, locs=None): return [np.random.rand(128)]
        def compare_faces(self, known, check, tolerance=0.6): return [True] * len(known)
        def face_distance(self, known, check): return np.zeros(len(known))
    face_recognition = MockFaceRecognition()

if cv2 is None:
    print("⚠️ WARNING: cv2 module not found. Running in MOCK mode.")
    class MockCV2:
        COLOR_BGR2RGB = 1
        IMREAD_COLOR = 1
        def cvtColor(self, src, code): return src
        def imdecode(self, buf, flags): return np.zeros((100, 100, 3), dtype=np.uint8)
    cv2 = MockCV2()

class FaceRecognitionSystem:
    def __init__(self, tolerance=0.6):
        self.known_face_encodings = []
        self.known_face_ids = []
        self.tolerance = tolerance
        self.load_face_data()
    
    def load_face_data(self):
        """Load saved face encodings"""
        if os.path.exists("face_data.dat"):
            try:
                with open("face_data.dat", "rb") as f:
                    data = pickle.load(f)
                    self.known_face_encodings = data["encodings"]
                    self.known_face_ids = data["ids"]
            except Exception as e:
                print(f"Error loading face data: {e}")
                self.known_face_encodings = []
                self.known_face_ids = []
    
    def save_face_data(self):
        """Save face encodings to file"""
        data = {
            "encodings": self.known_face_encodings,
            "ids": self.known_face_ids
        }
        with open("face_data.dat", "wb") as f:
            pickle.dump(data, f)
    
    def register_face(self, image_path, student_id):
        """Register new face"""
        try:
            image = face_recognition.load_image_file(image_path)
            face_locations = face_recognition.face_locations(image)
            
            if len(face_locations) == 0:
                return False, "No face detected"
            
            if len(face_locations) > 1:
                return False, "Multiple faces detected"
            
            face_encoding = face_recognition.face_encodings(image, face_locations)[0]
            
            # Check if face already exists
            if len(self.known_face_encodings) > 0:
                matches = face_recognition.compare_faces(
                    self.known_face_encodings, 
                    face_encoding,
                    tolerance=self.tolerance
                )
                
                if True in matches:
                    return False, "Face already registered"
            
            self.known_face_encodings.append(face_encoding)
            self.known_face_ids.append(student_id)
            self.save_face_data()
            
            return True, "Face registered successfully"
        except Exception as e:
            return False, f"Error processing face: {str(e)}"
    
    def recognize_from_camera(self, frame):
        """Recognize faces from camera frame"""
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Find all faces
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        
        recognized_students = []
        
        for face_encoding, face_location in zip(face_encodings, face_locations):
            # Compare with known faces
            if len(self.known_face_encodings) == 0:
                continue

            matches = face_recognition.compare_faces(
                self.known_face_encodings, 
                face_encoding,
                tolerance=self.tolerance
            )
            
            face_distances = face_recognition.face_distance(
                self.known_face_encodings, 
                face_encoding
            )
            
            best_match_index = np.argmin(face_distances) if len(face_distances) > 0 else None
            
            if best_match_index is not None and matches[best_match_index]:
                student_id = self.known_face_ids[best_match_index]
                confidence = 1 - face_distances[best_match_index]
                
                if confidence > 0.4:  # Lowered threshold slightly for MVP
                    recognized_students.append({
                        "student_id": student_id,
                        "confidence": round(float(confidence), 2),
                        "location": face_location
                    })
        
        return recognized_students
