import threading
import time
import cv2

from detection import ObjectDetector


class VideoCamera:
    def __init__(self, camera_index=0):

        print("[INFO] Initializing USB Camera...")

        self.video = cv2.VideoCapture(
            f"/dev/video{camera_index}",
            cv2.CAP_V4L2
        )

        if not self.video.isOpened():
            raise RuntimeError(
                f"Cannot open /dev/video{camera_index}"
            )

        # MJPEG gives much higher FPS
        self.video.set(
            cv2.CAP_PROP_FOURCC,
            cv2.VideoWriter_fourcc(*"MJPG")
        )

        # Lower resolution for Raspberry Pi
        self.video.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.video.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.video.set(cv2.CAP_PROP_FPS, 30)

        # Try to reduce buffering
        self.video.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.detector = ObjectDetector()

        self.raw_frame = None
        self.output_frame = None

        self.raw_lock = threading.Lock()
        self.output_lock = threading.Lock()

        self.running = True
        self.fps = 0

        # Camera thread
        self.capture_thread = threading.Thread(
            target=self.capture_frames,
            daemon=True
        )

        # Detection thread
        self.detect_thread = threading.Thread(
            target=self.detect_frames,
            daemon=True
        )

        self.capture_thread.start()
        self.detect_thread.start()

        print("[INFO] Camera Ready")

    #############################################################

    def capture_frames(self):

        while self.running:

            # Flush old buffered frames
            for _ in range(3):
                self.video.grab()

            grabbed, frame = self.video.retrieve()

            if not grabbed:
                continue

            with self.raw_lock:
                self.raw_frame = frame

    #############################################################

    def detect_frames(self):

        while self.running:

            with self.raw_lock:

                if self.raw_frame is None:
                    continue

                frame = self.raw_frame.copy()

            start = time.time()

            processed = self.detector.process_frame(frame)

            end = time.time()

            self.fps = 1 / (end - start)

            cv2.putText(
                processed,
                f"FPS : {self.fps:.2f}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0,255,255),
                2
            )

            with self.output_lock:
                self.output_frame = processed

    #############################################################

    def get_frame(self):

        with self.output_lock:

            if self.output_frame is None:
                return None

            frame = self.output_frame.copy()

        success, jpeg = cv2.imencode(
            ".jpg",
            frame,
            [
                int(cv2.IMWRITE_JPEG_QUALITY),
                70
            ]
        )

        if not success:
            return None

        return jpeg.tobytes()

    #############################################################

    def stop(self):

        self.running = False

        self.capture_thread.join()

        self.detect_thread.join()

        self.video.release()
