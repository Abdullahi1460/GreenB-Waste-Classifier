import customtkinter as ctk
import cv2
from PIL import Image, ImageTk
from ultralytics import YOLO
import threading
import time
import os
import serial
from datetime import datetime
import numpy as np

# --- Configuration & Guide ---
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

# Mapping based on previous script logic
MAPPING_LOGIC = {
    'battery': 'organic waste',
    'clothes': 'cardboard',
    'biological': 'cardboard',
    'green-glass': 'plastic'
}

class WasteApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("GreenB Sorting Machine - AI Waste Classifier")
        self.geometry("1100x700")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        # Variables
        self.running = False
        self.cap = None
        self.model = None
        self.serial_conn = None
        self.current_frame = None
        self.conf_threshold = 0.33
        self.video_source = "0" # Default webcam
        
        # Load logo image
        try:
            self.logo_img = ctk.CTkImage(light_image=Image.open("logo.png"), dark_image=Image.open("logo.png"), size=(50, 50))
        except Exception as e:
            print(f"Could not load logo: {e}")
            self.logo_img = None
        
        # UI Setup
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.show_setup_screen()
        
        # Load Model in background
        threading.Thread(target=self.load_model, daemon=True).start()

    def show_setup_screen(self):
        # Initial grid setup for setup screen
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.setup_container = ctk.CTkFrame(self, corner_radius=20, fg_color=["#ebebeb", "#242424"])
        self.setup_container.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.setup_container.grid_columnconfigure(0, weight=1)
        self.setup_container.grid_rowconfigure(0, weight=1)
        
        # Use a scrollable frame inside the container to ensure everything fits
        scroll_frame = ctk.CTkScrollableFrame(self.setup_container, fg_color="transparent", width=500, height=600)
        scroll_frame.grid(row=0, column=0, padx=40, pady=40, sticky="nsew")

        if getattr(self, "logo_img", None):
            ctk.CTkLabel(scroll_frame, text=" GreenB", image=self.logo_img, compound="left", font=ctk.CTkFont(size=40, weight="bold"), text_color="#2ec86f").pack(pady=(20, 10))
        else:
            ctk.CTkLabel(scroll_frame, text="🤖 GreenB", font=ctk.CTkFont(size=32, weight="bold"), text_color="#2ec86f").pack(pady=(20, 10))

        ctk.CTkLabel(scroll_frame, text="SORTING MACHINE CONFIGURATION", font=ctk.CTkFont(size=14, weight="bold"), text_color="gray").pack(pady=(0, 30))

        # Form Fields
        self.s_ip_entry = ctk.CTkEntry(scroll_frame, placeholder_text="IP Address (e.g. 192.168.1.59)", width=350, height=45)
        self.s_ip_entry.pack(pady=10)
        
        self.s_port_entry = ctk.CTkEntry(scroll_frame, placeholder_text="Port (default: 8080 or 554)", width=350, height=45)
        self.s_port_entry.pack(pady=10)
        
        self.s_user_entry = ctk.CTkEntry(scroll_frame, placeholder_text="Username", width=350, height=45)
        self.s_user_entry.pack(pady=10)
        
        self.s_pw_entry = ctk.CTkEntry(scroll_frame, placeholder_text="Password", show="*", width=350, height=45)
        self.s_pw_entry.pack(pady=10)

        self.s_path_entry = ctk.CTkEntry(scroll_frame, placeholder_text="Stream Path (e.g. /video)", width=350, height=45)
        self.s_path_entry.insert(0, "/video")
        self.s_path_entry.pack(pady=10)

        self.s_protocol = ctk.StringVar(value="http")
        protocol_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        protocol_frame.pack(pady=10)
        ctk.CTkRadioButton(protocol_frame, text="HTTP", variable=self.s_protocol, value="http", command=self.update_url_preview).pack(side="left", padx=10)
        ctk.CTkRadioButton(protocol_frame, text="HTTPS", variable=self.s_protocol, value="https", command=self.update_url_preview).pack(side="left", padx=10)
        ctk.CTkRadioButton(protocol_frame, text="RTSP", variable=self.s_protocol, value="rtsp", command=self.update_url_preview).pack(side="left", padx=10)

        # Field callbacks for live preview
        self.s_ip_entry.bind("<KeyRelease>", lambda e: self.update_url_preview())
        self.s_port_entry.bind("<KeyRelease>", lambda e: self.update_url_preview())
        self.s_user_entry.bind("<KeyRelease>", lambda e: self.update_url_preview())
        self.s_pw_entry.bind("<KeyRelease>", lambda e: self.update_url_preview())
        self.s_path_entry.bind("<KeyRelease>", lambda e: self.update_url_preview())

        ctk.CTkLabel(scroll_frame, text="URL PREVIEW:", font=ctk.CTkFont(size=10, weight="bold")).pack(pady=(10, 0))
        self.url_preview_lbl = ctk.CTkLabel(scroll_frame, text="", font=ctk.CTkFont(size=10), text_color="#3498db", wraplength=400)
        self.url_preview_lbl.pack(pady=(0, 10))

        self.setup_status = ctk.CTkLabel(scroll_frame, text="", text_color="#e74c3c")
        self.setup_status.pack(pady=5)

        self.conn_btn = ctk.CTkButton(scroll_frame, text="CONNECT & STREAM", font=ctk.CTkFont(weight="bold"), 
                                     height=55, width=350, fg_color="#2ec86f", hover_color="#20Af5C",
                                     command=self.initial_connect)
        self.conn_btn.pack(pady=(20, 10))
        
        self.webcam_btn = ctk.CTkButton(scroll_frame, text="Use Local Webcam (Source 0)", 
                                       height=45, width=350, fg_color="gray", hover_color="#555",
                                       command=lambda: self.initial_connect(webcam=True))
        self.webcam_btn.pack(pady=(10, 20))
        
        self.update_url_preview()

    def update_url_preview(self):
        source = self.construct_url()
        # Mask password in preview
        if "@" in source and ":" in source.split("@")[0]:
            parts = source.split("://")
            creds, rest = parts[1].split("@")
            user = creds.split(":")[0]
            source = f"{parts[0]}://{user}:*******@{rest}"
        self.url_preview_lbl.configure(text=source)

    def construct_url(self):
        ip = self.s_ip_entry.get().strip()
        port = self.s_port_entry.get().strip()
        user = self.s_user_entry.get().strip()
        password = self.s_pw_entry.get().strip()
        path = self.s_path_entry.get().strip()
        protocol = self.s_protocol.get()
        
        if not ip: return "Enter IP to preview URL"
        
        if path and not path.startswith('/'): path = '/' + path
        
        default_port = '8080' if protocol in ['http', 'https'] else '554'
        final_port = port or default_port
        
        if user and password:
            return f"{protocol}://{user}:{password}@{ip}:{final_port}{path}"
        else:
            return f"{protocol}://{ip}:{final_port}{path}"

    def initial_connect(self, webcam=False):
        if webcam:
            source = 0
            self.video_source = "0"
        else:
            source = self.construct_url()
            if "Enter IP" in source:
                self.setup_status.configure(text="❌ IP Address is required")
                return
            self.video_source = source

        self.setup_status.configure(text="🔄 Connecting...", text_color="#3498db")
        self.update() # Refresh UI

        # Try to open source with a faster timeout check
        self.update()
        
        # Use a separate thread to test connection as isOpened() can block
        def test_connection():
            try:
                temp_cap = cv2.VideoCapture(source)
                
                # Safely set timeout if supported by the OpenCV version
                if hasattr(cv2, 'CAP_PROP_TIMEOUT_MS'):
                    temp_cap.set(cv2.CAP_PROP_TIMEOUT_MS, 5000)
                
                if temp_cap.isOpened():
                    # Simple check: try to read one frame
                    ret, _ = temp_cap.read()
                    if ret:
                        self.after(0, lambda: self.on_connect_success(temp_cap))
                        return
                
                temp_cap.release()
                self.after(0, lambda: self.on_connect_fail(source))
            except Exception as e:
                self.after(0, lambda: self.on_connect_fail(f"{source} ({e})"))

        threading.Thread(target=test_connection, daemon=True).start()

    def on_connect_success(self, cap):
        self.cap = cap
        self.running = True
        self.setup_container.grid_forget()
        self.init_main_dashboard()
        threading.Thread(target=self.video_loop, daemon=True).start()

    def on_connect_fail(self, source):
        self.setup_status.configure(text=f"❌ Connection failed/timeout: {source}", text_color="#e74c3c")

    def init_main_dashboard(self):
        # Reset grid for main layout
        self.grid_columnconfigure(0, weight=0) # Sidebar column
        self.grid_columnconfigure(1, weight=1) # Main column
        
        self.create_sidebar()
        self.create_main_area()
        self.start_btn.configure(text="■ STOP CAMERA", fg_color="#e67e22")
        self.snap_btn.configure(state="normal")
        self.log(f"📹 Stream started: {self.video_source}")

    def load_model(self):
        try:
            self.log("📦 Loading YOLOv8 model...")
            self.model = YOLO('models/best_model.pt')
            self.log("✅ Model loaded successfully!")
        except Exception as e:
            self.log(f"❌ Error loading model: {e}")

    def create_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        
        if getattr(self, "logo_img", None):
            logo = ctk.CTkLabel(sidebar, text=" GreenB", image=self.logo_img, compound="left", font=ctk.CTkFont(size=28, weight="bold"), text_color="#2ec86f")
        else:
            logo = ctk.CTkLabel(sidebar, text="🤖 GreenB", font=ctk.CTkFont(size=24, weight="bold"), text_color="#2ec86f")
        logo.pack(pady=20, padx=20)

        # Settings Section
        ctk.CTkLabel(sidebar, text="VIDEO SOURCE", font=ctk.CTkFont(size=12, weight="bold")).pack(pady=(10, 0))
        self.source_entry = ctk.CTkEntry(sidebar, placeholder_text="0 or URL")
        self.source_entry.insert(0, "0")
        self.source_entry.pack(pady=5, padx=20)

        ctk.CTkLabel(sidebar, text="CONFIDENCE (%)", font=ctk.CTkFont(size=12, weight="bold")).pack(pady=(10, 0))
        self.conf_slider = ctk.CTkSlider(sidebar, from_=0.1, to=0.9, number_of_steps=8, command=self.update_conf)
        self.conf_slider.set(0.33)
        self.conf_slider.pack(pady=5, padx=20)
        self.conf_label = ctk.CTkLabel(sidebar, text="33%")
        self.conf_label.pack()

        ctk.CTkLabel(sidebar, text="IP CAMERA CONFIG", font=ctk.CTkFont(size=12, weight="bold")).pack(pady=(10, 0))
        self.ip_entry = ctk.CTkEntry(sidebar, placeholder_text="IP Address")
        self.ip_entry.pack(pady=2, padx=20)
        
        self.port_entry = ctk.CTkEntry(sidebar, placeholder_text="Port (e.g. 554, 8080)")
        self.port_entry.pack(pady=2, padx=20)
        
        self.user_entry = ctk.CTkEntry(sidebar, placeholder_text="Username")
        self.user_entry.pack(pady=2, padx=20)
        
        self.pw_entry = ctk.CTkEntry(sidebar, placeholder_text="Password", show="*")
        self.pw_entry.pack(pady=2, padx=20)

        ctk.CTkLabel(sidebar, text="SERIAL PORT", font=ctk.CTkFont(size=12, weight="bold")).pack(pady=(10, 0))
        self.port_serial_entry = ctk.CTkEntry(sidebar, placeholder_text="COM3, /dev/tty...")
        self.port_serial_entry.insert(0, "COM35")
        self.port_serial_entry.pack(pady=5, padx=20)
        
        self.conn_btn = ctk.CTkButton(sidebar, text="Connect ESP32", command=self.toggle_serial)
        self.conn_btn.pack(pady=10, padx=20)

        # Action Buttons
        self.start_btn = ctk.CTkButton(sidebar, text="▶ START CAMERA", font=ctk.CTkFont(weight="bold"), 
                                      fg_color="#2ec86f", hover_color="#20Af5C", command=self.toggle_camera)
        self.start_btn.pack(pady=(30, 10), padx=20)
        
        self.upload_btn = ctk.CTkButton(sidebar, text="📁 UPLOAD IMAGE", command=self.upload_image)
        self.upload_btn.pack(pady=10, padx=20)
        
        self.snap_btn = ctk.CTkButton(sidebar, text="📸 SNAPSHOT", command=self.take_snapshot, state="disabled")
        self.snap_btn.pack(pady=10, padx=20)

        self.status_label = ctk.CTkLabel(sidebar, text="Ready", text_color="gray")
        self.status_label.pack(side="bottom", pady=20)

    def create_main_area(self):
        main_frame = ctk.CTkFrame(self, corner_radius=15, fg_color="transparent")
        main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(0, weight=3)
        main_frame.grid_rowconfigure(1, weight=1)

        # Display Container
        self.display_lbl = ctk.CTkLabel(main_frame, text="Camera Feed Not Started", 
                                      fg_color="#1a1a1a", corner_radius=10)
        self.display_lbl.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # Info Cards
        info_frame = ctk.CTkFrame(main_frame, corner_radius=10)
        info_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        info_frame.grid_columnconfigure((0, 1), weight=1)

        # Detection Summary
        summary_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
        summary_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ctk.CTkLabel(summary_frame, text="LAST DETECTION", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w")
        self.det_class_lbl = ctk.CTkLabel(summary_frame, text="None", font=ctk.CTkFont(size=22, weight="bold"), text_color="#2ec86f")
        self.det_class_lbl.pack(anchor="w")
        
        self.det_action_lbl = ctk.CTkLabel(summary_frame, text="Waiting for input...", font=ctk.CTkFont(size=14), wraplength=400, justify="left")
        self.det_action_lbl.pack(anchor="w", pady=5)

        # Logs
        log_frame = ctk.CTkFrame(info_frame, fg_color="#101010", corner_radius=5)
        log_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.log_text = ctk.CTkTextbox(log_frame, font=ctk.CTkFont(family="Consolas", size=10), fg_color="transparent")
        self.log_text.pack(expand=True, fill="both")
        
        # Sync setup fields to sidebar fields if needed
        self.sync_sidebar_fields()
        
        self.log("GreenB Sorting Machine v1.0 Initialized")

    def sync_sidebar_fields(self):
        # Fill sidebar fields with what was entered in setup
        if hasattr(self, 's_ip_entry'):
            self.ip_entry.insert(0, self.s_ip_entry.get())
            self.port_entry.insert(0, self.s_port_entry.get())
            self.user_entry.insert(0, self.s_user_entry.get())
            self.pw_entry.insert(0, self.s_pw_entry.get())

    def log(self, msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {msg}"
        print(formatted_msg) # Always mirror to terminal for debugging
        
        # Only attempt to write to UI if it's been initialized
        if hasattr(self, 'log_text') and self.log_text:
            try:
                self.log_text.insert("end", formatted_msg + "\n")
                self.log_text.see("end")
            except:
                pass

    def update_conf(self, val):
        self.conf_threshold = val
        self.conf_label.configure(text=f"{int(val*100)}%")

    def toggle_serial(self):
        if self.serial_conn:
            self.serial_conn.close()
            self.serial_conn = None
            self.conn_btn.configure(text="Connect ESP32", fg_color=["#3B8ED0", "#1F6AA5"])
            self.log("🔌 Serial Disconnected")
        else:
            port = self.port_serial_entry.get()
            try:
                self.serial_conn = serial.Serial(port, 115200, timeout=0.1)
                self.conn_btn.configure(text="Disconnect ESP32", fg_color="#e74c3c")
                self.log(f"✅ Serial Connected to {port}")
            except Exception as e:
                self.log(f"❌ Serial Error: {e}")

    def toggle_camera(self):
        if self.running:
            self.running = False
            self.start_btn.configure(text="▶ START CAMERA", fg_color="#2ec86f")
            self.snap_btn.configure(state="disabled")
            if self.cap:
                self.cap.release()
            self.display_lbl.configure(text="Camera Feed Stopped", image="")
        else:
            # Check if using manual IP Config
            ip = self.ip_entry.get().strip()
            port = self.port_entry.get().strip()
            user = self.user_entry.get().strip()
            password = self.pw_entry.get().strip()
            
            if ip:
                # Construct IP Camera URL (assuming RTSP by default, can be modified)
                if user and password:
                    source = f"rtsp://{user}:{password}@{ip}:{port or '554'}/h264_stream"
                else:
                    source = f"http://{ip}:{port or '8080'}/video"
                self.log(f"🔗 Attempting IP Camera: {ip}")
            else:
                source = self.source_entry.get()
                if source.isdigit(): source = int(source)
            
            self.cap = cv2.VideoCapture(source)
            if not self.cap.isOpened():
                self.log(f"❌ Failed to open source: {source}")
                return
                
            self.running = True
            self.start_btn.configure(text="■ STOP CAMERA", fg_color="#e67e22")
            self.snap_btn.configure(state="normal")
            self.log(f"📹 Camera Started: {source if not password else '***'}")
            threading.Thread(target=self.video_loop, daemon=True).start()

    def video_loop(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                self.log("⚠️ Failed to grab frame")
                break
            
            # Process Frame
            processed_frame = self.process_detection(frame)
            
            # Convert to PIL for Tkinter
            img = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(img)
            
            # Resize to fit display label while maintaining aspect ratio
            display_w = self.display_lbl.winfo_width()
            display_h = self.display_lbl.winfo_height()
            if display_w > 1 and display_h > 1:
                img.thumbnail((display_w, display_h))
            
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            
            self.current_frame = processed_frame
            self.display_lbl.configure(image=ctk_img, text="")
            
        self.running = False

    def process_detection(self, frame):
        if self.model is None: return frame
        
        results = self.model(frame, conf=self.conf_threshold, verbose=False)
        annotated_frame = frame.copy()
        
        detections = results[0].boxes
        if len(detections) > 0:
            # Sort by confidence and take the highest one for physical feedback
            best_det = sorted(detections, key=lambda x: x.conf[0], reverse=True)[0]
            class_id = int(best_det.cls[0])
            original_label = self.model.names[class_id]
            
            # Apply user's specific mapping logic
            mapped_label = MAPPING_LOGIC.get(original_label.lower(), original_label.lower())
            
            # Find action
            action = "Check local guidelines ❓"
            for key, val in WASTE_GUIDE.items():
                if key.lower() in mapped_label:
                    action = val
                    break
            
            # Update UI (thread-safe)
            self.after(0, lambda: self.update_result_ui(mapped_label, action))
            
            # Send to Serial
            if self.serial_conn:
                try:
                    self.serial_conn.write(f"{mapped_label}\n".encode())
                except: pass
            
            # Draw on frame (simplified drawing for speed)
            for det in detections:
                box = det.xyxy[0].tolist()
                conf = float(det.conf[0])
                label = self.model.names[int(det.cls[0])]
                label = MAPPING_LOGIC.get(label.lower(), label)
                
                x1, y1, x2, y2 = map(int, box)
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (111, 200, 46), 2)
                cv2.putText(annotated_frame, f"{label} {conf:.2f}", (x1, y1-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (111, 200, 46), 2)

        return annotated_frame

    def update_result_ui(self, label, action):
        self.det_class_lbl.configure(text=label.upper())
        self.det_action_lbl.configure(text=action)

    def upload_image(self):
        file_path = ctk.filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.webp")]
        )
        if not file_path: return
        
        self.log(f"📥 Image uploaded: {os.path.basename(file_path)}")
        img_cv = cv2.imread(file_path)
        if img_cv is not None:
            # Run one-time detection
            processed = self.process_detection(img_cv)
            
            # Show processed image
            img_rgb = cv2.cvtColor(processed, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)
            
            display_w = self.display_lbl.winfo_width()
            display_h = self.display_lbl.winfo_height()
            img_pil.thumbnail((display_w, display_h))
            
            ctk_img = ctk.CTkImage(light_image=img_pil, dark_image=img_pil, size=img_pil.size)
            self.display_lbl.configure(image=ctk_img, text="")
            self.current_frame = processed

    def take_snapshot(self):
        if self.current_frame is not None:
            filename = f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(filename, self.current_frame)
            self.log(f"📸 Saved snapshot: {filename}")

if __name__ == "__main__":
    app = WasteApp()
    app.mainloop()
