# webcam_detection.py
import cv2
import torch
from ultralytics import YOLO
import numpy as np
import time
from datetime import datetime

class WasteDetector:
    def __init__(self, model_path='models/best_model.pt', conf_threshold=0.5, source=0):
        """
        Initialize waste detector with webcam
        
        Args:
            model_path: Path to trained YOLOv8 model
            conf_threshold: Confidence threshold for detections
            source: Webcam index (0) or IP camera URL
        """
        print("="*60)
        print("♻️  Waste Classification - Webcam Detection")
        print("="*60)
        
        # Load model
        print(f"\n📦 Loading model: {model_path}")
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold
        print("✅ Model loaded successfully!")
        
        # Dynamically load class names from the model
        self.class_names = self.model.names
        
        # Generate distinct colors for each class
        np.random.seed(42)
        self.colors = {
            class_id: tuple(int(c) for c in np.random.randint(0, 255, 3))
            for class_id in self.class_names.keys()
        }
        
        # Initialize webcam
        print(f"\n🔄 Connecting to video source: {source}...")
        self.cap = cv2.VideoCapture(source)
        if not self.cap.isOpened():
            print(f"❌ Error: Could not open video source '{source}'")
            exit()
        
        print(f"\n🎥 Webcam initialized successfully!")
        print(f"📊 Confidence threshold: {conf_threshold:.1%}")
        
        # FPS calculation
        self.fps = 0
        self.frame_count = 0
        self.start_time = time.time()
        
    def draw_detections(self, frame, detections):
        """Draw bounding boxes and labels on frame"""
        h, w = frame.shape[:2]
        
        for det in detections:
            # Get detection info
            bbox = det['bbox']
            class_id = det['class_id']
            confidence = det['confidence']
            class_name = det['class']
            
            # Calculate bounding box coordinates
            x1 = int(bbox[0])
            y1 = int(bbox[1])
            x2 = int(bbox[2])
            y2 = int(bbox[3])
            
            # Get color for this class
            color = self.colors.get(class_id, (0, 255, 0))
            
            # Draw rectangle
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            
            # Create label
            label = f"{class_name}: {confidence:.1%}"
            
            # Calculate label size
            (label_w, label_h), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
            )
            
            # Draw label background
            cv2.rectangle(frame, (x1, y1 - label_h - 5), 
                         (x1 + label_w, y1), color, -1)
            
            # Draw label text
            cv2.putText(frame, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return frame
    
    def run_detection(self):
        """Run real-time waste detection"""
        
        print("\n🎯 Starting real-time waste detection...")
        print("Controls:")
        print("  • 'q' - Quit")
        print("  • 's' - Save screenshot")
        print("  • 'c' - Change confidence threshold")
        print("  • 'h' - Show/hide help")
        print("\n" + "-"*60)
        
        help_visible = True
        
        while True:
            # Read frame from webcam
            ret, frame = self.cap.read()
            if not ret:
                print("Failed to grab frame")
                break
            
            # Run inference
            results = self.model(frame, conf=self.conf_threshold)
            
            # Extract detections
            detections = []
            if results[0].boxes is not None:
                for box in results[0].boxes:
                    class_id = int(box.cls[0])
                    class_name = self.class_names[class_id]
                    
                    if class_name.lower() == 'battery':
                        class_name = 'organic waste'
                    elif class_name.lower() in ['clothes', 'biological']:
                        class_name = 'cardboard'
                    elif class_name.lower() == 'green-glass':
                        class_name = 'plastic'
                        
                    detections.append({
                        'class': class_name,
                        'class_id': class_id,
                        'confidence': float(box.conf[0]),
                        'bbox': box.xyxy[0].tolist()
                    })
            
            # Draw detections
            frame = self.draw_detections(frame, detections)
            
            # Calculate and display FPS
            self.frame_count += 1
            if time.time() - self.start_time > 1:
                self.fps = self.frame_count
                self.frame_count = 0
                self.start_time = time.time()
            
            # Display info
            cv2.putText(frame, f"FPS: {self.fps}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, f"Detections: {len(detections)}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, f"Confidence: {self.conf_threshold:.1%}", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Show help text
            if help_visible:
                help_text = [
                    "Controls:",
                    "q - Quit",
                    "s - Screenshot",
                    "c - Change confidence",
                    "h - Hide/Show help"
                ]
                y_pos = frame.shape[0] - 120
                for text in help_text:
                    cv2.putText(frame, text, (10, y_pos),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    y_pos += 20
            
            # Display frame
            cv2.imshow('Waste Detection - Press q to quit', frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("\n👋 Quitting...")
                break
            
            elif key == ord('s'):
                # Save screenshot
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"waste_detection_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"📸 Screenshot saved: {filename}")
            
            elif key == ord('c'):
                # Change confidence threshold
                try:
                    new_conf = float(input("\nEnter new confidence threshold (0.1-0.9): "))
                    if 0.1 <= new_conf <= 0.9:
                        self.conf_threshold = new_conf
                        print(f"✅ Confidence threshold set to: {self.conf_threshold:.1%}")
                    else:
                        print("❌ Please enter a value between 0.1 and 0.9")
                except:
                    print("❌ Invalid input")
            
            elif key == ord('h'):
                help_visible = not help_visible
        
        # Cleanup
        self.cap.release()
        cv2.destroyAllWindows()
        print("\n✅ Webcam detection stopped")

if __name__ == "__main__":
    # Initialize detector
    # The IP Webcam Android app requires the /video path.
    # Because your app has a password set (401 Unauthorized error), you must include it in the URL!
    # Format: "https://USERNAME:PASSWORD@192.168.1.59:8080/video"
    # Replace "admin" and "password" with your actual login details from the app.
    video_source = "https://GreenB:12345678@192.168.1.59:8080/video"
    
    # Example if your username is "user" and password is "1234":
    # video_source = "https://user:1234@192.168.1.59:8080/video"
    
    detector = WasteDetector(model_path='models/best_model.pt', conf_threshold=0.33, source=video_source)
    
    # Run detection
    detector.run_detection()