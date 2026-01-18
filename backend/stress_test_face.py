import cv2
import face_recognition
import time
import psutil
import os

# Create dummy video if not exists or use webcam
video_source = 0
if os.path.exists('test_video.mp4'):
    video_source = 'test_video.mp4'

cap = cv2.VideoCapture(video_source)
start_time = time.time()
frames_processed = 0

print("Starting Face Recognition Stress Test...")
try:
    while frames_processed < 100: # Limit to 100 for quick test
        ret, frame = cap.read()
        if not ret: 
            print("End of video stream.")
            break
            
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # Just detection for stress test
        locations = face_recognition.face_locations(rgb_frame)
        
        # Simulate encoding (expensive part)
        if len(locations) > 0:
            encodings = face_recognition.face_encodings(rgb_frame, locations)
            
        frames_processed += 1
        if frames_processed % 10 == 0:
            print(f"Processed {frames_processed} frames. CPU: {psutil.cpu_percent()}%")
            
except KeyboardInterrupt:
    print("Test stopped.")

elapsed = time.time() - start_time
print(f"Total Frames: {frames_processed}")
print(f"Total Time: {elapsed:.2f}s")
if elapsed > 0:
    print(f"Avg FPS: {frames_processed / elapsed:.2f}")

cap.release()
