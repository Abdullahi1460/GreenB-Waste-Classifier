import cv2
import tkinter as tk
from tkinter import filedialog
from ultralytics import YOLO
import os
import serial
import time

# Guide mapping class names to disposal actions
WASTE_GUIDE = {
    'cardboard': 'Recycle Bin ♻️ (Please flatten first)',
    'paper': 'Recycle Bin ♻️ (Clean and dry only)',
    'glass': 'Glass Recycling 🍾',
    'green-glass': 'Glass Recycling 🍾 (Green Glass)',
    'brown-glass': 'Glass Recycling 🍾 (Brown Glass)',
    'white-glass': 'Glass Recycling 🍾 (Clear Glass)',
    'metal': 'Recycle Bin 🥫 (Rinse cans first)',
    'plastic': 'Recycle Bin ♻️ (Empty and rinse)',
    'biological': 'Compost Bin 🍏 / Organic Waste',
    'biodegradable': 'Compost Bin 🍏 / Organic Waste',
    'organic waste': 'Compost Bin 🍏 / Organic Waste',
    'trash': 'General Waste 🗑️ (Landfill)',
    'clothes': 'Textile Donation 👕',
    'shoes': 'Textile Donation 👟',
    'battery': 'Hazardous Waste 🔋 (E-Waste Drop-off)'
}

def select_image():
    """Opens a file manager dialog to select an image."""
    root = tk.Tk()
    root.withdraw()  # Hide the main window
    
    # Open file dialog
    file_path = filedialog.askopenfilename(
        title="Select an image file",
        filetypes=[
            ("Image files", "*.jpg *.jpeg *.png *.bmp *.webp"),
            ("All files", "*.*")
        ]
    )
    return file_path

def main():
    print("="*60)
    print("♻️  Waste Classification - Image Detection")
    print("="*60)
    
    print("\nPlease select an image file from the popup dialog...")
    image_path = select_image()
    
    if not image_path:
        print("❌ No image selected. Exiting.")
        return
        
    print(f"✅ Selected image: {image_path}")
    
    print("\n🔌 Connecting to ESP32 via Serial...")
    try:
        # NOTE: Change 'COM3' to your ESP32's actual COM port (e.g., 'COM5')
        esp32_serial = serial.Serial('COM35', 115200, timeout=1)
        time.sleep(2) # Wait for the connection to initialize
        print("✅ Serial connection established!")
    except Exception as e:
        print(f"⚠️ Could not connect to ESP32 (is it plugged in or is another app using it?): {e}")
        esp32_serial = None
        
    model_path = 'models/best_model.pt'
    
    print(f"\n📦 Loading model: {model_path}")
    try:
        model = YOLO(model_path)
        print("✅ Model loaded successfully!")
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return
        
    # Read the image
    img = cv2.imread(image_path)
    if img is None:
        print(f"❌ Error reading image: {image_path}")
        return
        
    print("\n🎯 Running detection...")
    # Run inference with a lower confidence threshold to catch more items
    conf_thresh = 0.25
    results = model(img, conf=conf_thresh)
    
    # INTERCEPT AND RENAME CLASSES HERE:
    # Overwrite the result names before plotting or printing
    if results[0].names:
        for key, value in results[0].names.items():
            if value.lower() == 'battery':
                results[0].names[key] = 'organic waste'
            elif value.lower() in ['clothes', 'biological']:
                results[0].names[key] = 'cardboard'
    
    # Print the detections to the console
    boxes = results[0].boxes
    if len(boxes) == 0:
        print(f"⚠️ No objects detected with confidence >= {conf_thresh:.2f}")
    else:
        print(f"✅ Detected {len(boxes)} object(s):")
        for i, box in enumerate(boxes):
            class_id = int(box.cls[0])
            class_name = results[0].names[class_id]
            confidence = float(box.conf[0])
            
            # Determine disposal action
            action = "Check local guidelines ❓"
            for key, val in WASTE_GUIDE.items():
                if key.lower() in class_name.lower():
                    action = val
                    break
                    
            print(f"  {i+1}. {class_name} (Confidence: {confidence:.2f})")
            print(f"     -> How to dispose: {action}")
            
            # Send data to ESP32
            if esp32_serial:
                try:
                    data_to_send = f"{class_name}\n"
                    esp32_serial.write(data_to_send.encode('utf-8'))
                    print(f"     -> 📶 Sent to ESP32: {class_name}")
                    
                    # Wait briefly for ESP32 to process and respond
                    time.sleep(0.1)
                    
                    # Read the response from ESP32 (if it prints anything back)
                    while esp32_serial.in_waiting > 0:
                        response = esp32_serial.readline().decode('utf-8', errors='ignore').strip()
                        if response:
                            print(f"     <- 🤖 ESP32 Replied: {response}")
                            
                except Exception as e:
                    print(f"     -> ⚠️ Error communicating with ESP32: {e}")
    
    # Plot results on image
    res_plotted = results[0].plot()
    
    # Save output image
    filename = os.path.basename(image_path)
    output_path = f"detected_{filename}"
    cv2.imwrite(output_path, res_plotted)
    print(f"\n📸 Detection saved to: {output_path}")
    
    # Display the result
    print("Displaying result. Press any key on the image window to close it.")
    cv2.imshow("Waste Detection Result - Press any key to close", res_plotted)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    if esp32_serial and esp32_serial.is_open:
        esp32_serial.close()
        print("🔌 Serial connection closed.")
        
    print("✅ Done!")

if __name__ == "__main__":
    main()
