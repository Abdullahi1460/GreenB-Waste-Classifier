import serial
import time
import threading
import sys

def read_from_port(ser):
    """Continuously read from the serial port and print incoming messages."""
    while True:
        try:
            if ser.in_waiting > 0:
                reading = ser.readline().decode('utf-8', errors='ignore').strip()
                if reading:
                    print(f"\n[ESP32]: {reading}")
                    # Reprint input prompt
                    print("Enter label to send (or 'exit' to quit): ", end="", flush=True)
        except Exception:
            break
        time.sleep(0.05)

def main():
    print("========================================")
    print("  GreenB ESP32 Serial Test Simulator  ")
    print("========================================")
    print("This script allows you to test your ESP32")
    print("hardware without running the AI camera code.")

    # Get port
    port = input("\nEnter ESP32 COM port (default COM35): ").strip().upper()
    if not port:
        port = "COM35"
    elif port.isdigit():
        port = f"COM{port}"
        
    # Connect
    try:
        print(f"🔌 Connecting to {port} at 115200 baud...")
        ser = serial.Serial(port, 115200, timeout=0.1)
        print("✅ Connected!")
    except Exception as e:
        print(f"❌ Failed to connect to {port}: {e}")
        return

    # Start listening to ESP32 responses in the background
    listener_thread = threading.Thread(target=read_from_port, args=(ser,), daemon=True)
    listener_thread.start()

    print("\n----------------------------------------")
    print("Type a waste label OR its number to send to ESP32.")
    print("----------------------------------------")
    
    # Pre-defined common labels
    common_labels = [
        "cardboard", "paper", "glass", "metal", 
        "plastic", "organic waste", "trash", 
        "clothes", "battery", "green-glass"
    ]
    
    for i, lbl in enumerate(common_labels, 1):
        print(f"{i}) {lbl}")
    print("----------------------------------------")
    print("Type 'exit' to quit.")

    # Input loop
    while True:
        try:
            user_input = input("\nEnter label number or text (or 'exit' to quit): ").strip()
            
            if user_input.lower() == 'exit':
                break
                
            label = ""
            
            # Check if user typed a number
            if user_input.isdigit():
                idx = int(user_input) - 1
                if 0 <= idx < len(common_labels):
                    label = common_labels[idx]
                else:
                    print("❌ Invalid number. Try again.")
                    continue
            elif user_input:
                label = user_input
                
            if label:
                # IMPORTANT: The GUI sends a newline character (\n) after the label
                # so the ESP32 knows when the message is complete.
                data_to_send = f"{label}\n"
                ser.write(data_to_send.encode('utf-8'))
                print(f"📤 Sent to ESP32: '{label}'")
        
        except KeyboardInterrupt:
            break

    print("\nClosing connection...")
    ser.close()
    print("Goodbye!")

if __name__ == "__main__":
    main()
