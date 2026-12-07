import cv2
import numpy as np
from ultralytics import YOLO
from config import Config


class ObjectDetector:

  def __init__(self, model_path="models/yolo26n.pt"):
    print("[INFO] Loading YOLO model for high-speed detection...")
    self.model = YOLO(model_path)
    self.detected_labels = set()

  def process_frame(self, frame):
    # OPTIMIZATION: Use imgsz=416 for fast inference on Raspberry Pi
    # while keeping HD display quality untouched.
    inference_imgsz = 416
    
    # Run YOLO inference
    results = self.model(
        frame,
        imgsz=inference_imgsz,
        verbose=False,
        conf=0.40,  # Slightly lower base threshold to catch items before labeling them unknown
        iou= 0.45,
        device= "cpu",
   
    )

    self.detected_labels.clear()
    unknown_count = 0

    for r in results:
      boxes = r.boxes
      for box in boxes:
        confidence = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cls_id = int(box.cls[0])
        
        # Check if the model has a valid name/label or if confidence is borderline
        if cls_id < len(self.model.names) and confidence >= 0.35:
          label = self.model.names[cls_id]
          self.detected_labels.add(label)
          text = f"{label} {confidence * 100:.1f}%"
          
          # GREEN BOX for Known Objects
          cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
          cv2.putText(
              frame,
              text,
              (x1, max(y1 - 10, 20)),
              cv2.FONT_HERSHEY_SIMPLEX,
              0.6,
              (0, 255, 0),
              2,
              cv2.LINE_AA,
          )
        else:
          # UNKNOWN OBJECT (detected shape/blob, but model is unsure)
          unknown_count += 1
          text = f"unknown {confidence * 100:.1f}%"
          
          # RED BOX for Unknown Objects
          cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
          cv2.putText(
              frame,
              text,
              (x1, max(y1 - 10, 20)),
              cv2.FONT_HERSHEY_SIMPLEX,
              0.6,
              (0, 0, 255),
              2,
              cv2.LINE_AA,
          )

    # Display total count of unknown items on the top-left section
    if unknown_count > 0:
      cv2.putText(
          frame,
          f"Unknown Count: {unknown_count}",
          (30, 60),
          cv2.FONT_HERSHEY_SIMPLEX,
          0.7,
          (0, 0, 255),
          2,
          cv2.LINE_AA,
      )
    elif not self.detected_labels:
      cv2.putText(
          frame,
          "No Objects Detected",
          (30, 60),
          cv2.FONT_HERSHEY_SIMPLEX,
          0.7,
          (0, 0, 255),
          2,
          cv2.LINE_AA,
      )

    return frame

  def get_current_labels(self):
    return list(self.detected_labels)
