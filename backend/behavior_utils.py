import cv2
import mediapipe as mp
import numpy as np
import time

class BehaviorEngine:
    def __init__(self):
        try:
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
                refine_landmarks=True
            )
            self.mp_pose = mp.solutions.pose
            self.pose = self.mp_pose.Pose(
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.available = True
        except Exception as e:
            print(f"⚠️ MediaPipe Init Error: {e}. Behavior AI will be disabled.")
            self.available = False
            self.face_mesh = None
            self.pose = None

    def calculate_ear(self, eye_landmarks):
        # Vertical / Horizontal distance ratio
        # Simple approximation for MVP
        v1 = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
        v2 = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
        h = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
        ear = (v1 + v2) / (2.0 * h)
        return ear

    def analyze_frame(self, image_path=None, image_array=None):
        """
        Returns: {
            "focus_score": int,
            "sleep_score": int,
            "distraction_score": int,
            "status": str
        }
        """
        if image_path:
            image = cv2.imread(image_path)
        else:
            image = image_array

        if image is None:
            return None
            
        if not self.available:
            return {
                "focus_score": 0, 
                "sleep_score": 0, 
                "distraction_score": 0, 
                "status": "AI Disabled"
            }

        h, w, c = image.shape
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # 1. Face Mesh Analysis
        mesh_results = self.face_mesh.process(rgb_image)
        
        sleep_score = 0
        distraction_score = 0
        focus_score = 100
        status = "Focused"

        if not mesh_results.multi_face_landmarks:
            return {
                "focus_score": 0,
                "sleep_score": 0,
                "distraction_score": 100, # Face not found = Distracted/Away
                "status": "Absent/Away"
            }
        
        landmarks = mesh_results.multi_face_landmarks[0].landmark
        
        # --- HEAD POSE (Simplistic approximation using nose & ears) ---
        nose_tip = np.array([landmarks[1].x, landmarks[1].y, landmarks[1].z])
        left_ear = np.array([landmarks[234].x, landmarks[234].y, landmarks[234].z])
        right_ear = np.array([landmarks[454].x, landmarks[454].y, landmarks[454].z])
        
        # Calculate yaw (turning left/right)
        ear_mid = (left_ear + right_ear) / 2
        yaw_diff = nose_tip[0] - ear_mid[0]
        
        # Thresholds (tuned roughly for MVP)
        if abs(yaw_diff) > 0.15: # Turned away
            distraction_score = 80
            focus_score -= 50
            status = "Distracted (Head Turn)"

        # --- EYE STATE (Sleep) ---
        # Right eye indices (approx)
        right_eye_indices = [362, 385, 387, 263, 373, 380]
        # Get coordinates
        right_eye_coords = np.array([[landmarks[i].x, landmarks[i].y] for i in right_eye_indices])
        
        # EAR Calculation (simplified 2D)
        v_dist = np.linalg.norm(right_eye_coords[1] - right_eye_coords[5])
        h_dist = np.linalg.norm(right_eye_coords[0] - right_eye_coords[3])
        ear = v_dist / (h_dist + 1e-6)
        
        if ear < 0.22: # Eyes closed
            sleep_score = 90
            focus_score -= 80
            status = "Sleeping/Drowsy"
            
        # Normalize scores
        focus_score = max(0, min(100, focus_score))
        
        return {
            "focus_score": focus_score,
            "sleep_score": sleep_score,
            "distraction_score": distraction_score,
            "status": status
        }
