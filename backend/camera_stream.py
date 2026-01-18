import cv2
import threading
import time

class CameraStream:
    def __init__(self, camera_id=0):
        self.camera_id = camera_id
        self.cap = None
        self.frame = None
        self.running = False
        self.thread = None
    
    def start(self):
        self.cap = cv2.VideoCapture(self.camera_id)
        self.running = True
        self.thread = threading.Thread(target=self._update_frame)
        self.thread.start()
        time.sleep(1.0)  # Allow camera to warm up
        return self.cap.isOpened()
    
    def _update_frame(self):
        while self.running:
            if self.cap:
                ret, frame = self.cap.read()
                if ret:
                    self.frame = frame
                else:
                    time.sleep(0.1)
    
    def get_frame(self):
        return self.frame
    
    def get_jpeg_frame(self):
        if self.frame is not None:
            ret, jpeg = cv2.imencode('.jpg', self.frame)
            return jpeg.tobytes()
        return None
    
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        if self.cap:
            self.cap.release()
