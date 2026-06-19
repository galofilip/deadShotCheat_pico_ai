import ctypes
import time
import cv2
import numpy as np
from ultralytics import YOLO
import mss
import serial

# 1. Force High-DPI Fix (Standard Practice)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:
    pass



# --- SETUP ---
model = YOLO('best.pt') 


# 2. AUTO-DETECT RESOLUTION WITH MSS
sct = mss.mss()

# mss returns a list: [0]=All, [1]=Primary, [2]=Secondary...
if len(sct.monitors) > 2:
    # We found a 3rd item (index 2), which is the 2nd physical monitor
    monitor_index = 2
    print("\n[+] SECONDARY MONITOR DETECTED!")
    print("[+] Switching AI Vision to Monitor 2.")
else:
    # Only 2 items (All + Primary), so we stick to Primary
    monitor_index = 1
    print("\n[-] No secondary monitor found.")
    print("[*] Using Primary Monitor (Monitor 1).")


monitor = sct.monitors[monitor_index]
screenX = monitor["width"]
screenY = monitor["height"]
monitor_left = monitor["left"] # Important for multi-screen offsets
monitor_top = monitor["top"]

print(f"[*] Monitor Resolution: {screenX}x{screenY}")
print(f"[*] Monitor Offset: Left={monitor_left}, Top={monitor_top}\n")

# 3. SETUP CAPTURE BOX
box_size = 416 # Standard YOLO input size

# Calculate the perfect center dynamically
offSetX = (screenX - box_size) // 2
offSetY = (screenY - box_size) // 2
centerX = screenX // 2
centerY = screenY // 2

# Define the capture area
# We must add monitor_left/top so mss knows WHICH screen to grab
monitor_area = {
    "top": monitor_top + offSetY, 
    "left": monitor_left + offSetX, 
    "width": box_size, 
    "height": box_size
}
print(f"Capture Area: {monitor_area}")

# 4. SERIAL CONNECTION
try:
    pico = serial.Serial('COM7', 115200, timeout=0.01, write_timeout=0)
    pico.dtr = True  
    pico.rts = True  
    time.sleep(1) 
    print(f"Connected to Pico on COM7")
except Exception as e:
    print(f"ERROR: Could not open COM7. {e}")
    exit()

# TUNING SETTINGS
smoothing = 0.5  # Increased to 0.5 for stronger pull
y_offset = 0.15  # Aim at 15% from top of box (Neck/Head area)
sensitivity_multiplier = (2/3)
print(f"sens multiplier = {sensitivity_multiplier}")

print("AI Started. Switch to windowed mode to test alignment.")

while True:
    # 1. Flush old commands to prevent lag
    pico.reset_output_buffer()

    # CAPTURE FRAME
    screenshot = sct.grab(monitor_area)
    frame = np.array(screenshot)
    frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

    if frame is not None:
        results = model.predict(frame, conf=0.25, iou=0.5, stream=False, verbose=False)
        annotated_frame = frame.copy()
        
        # DRAW ALIGNMENT CROSS (BLUE)
        # This MUST overlap your game crosshair perfectly now
        cv2.line(annotated_frame, (box_size // 2, 0), (box_size // 2, box_size), (255, 0, 0), 2)
        cv2.line(annotated_frame, (0, box_size // 2), (box_size, box_size // 2), (255, 0, 0), 2)
        
        target_dx, target_dy = 0, 0
        found_target = False

        for r in results:
            annotated_frame = r.plot()
            bestBoxIndex = -1
            biggestHeight = 0

            for i, box in enumerate(r.boxes):
                coords = box.xyxy[0].tolist()
                height = coords[3] - coords[1]
                if height > biggestHeight:
                    biggestHeight, bestBoxIndex = height, i

            if bestBoxIndex != -1:
                pos = r.boxes[bestBoxIndex].xyxy[0].tolist()
                
                # Calculate absolute head position
                # x1 + (width / 2) + offset
                headX = pos[0] + ((pos[2] - pos[0]) / 2) + offSetX
                headY = pos[1] + ((pos[3] - pos[1]) * y_offset) + offSetY
                
                # Calculate distance from the REAL center
                target_dx = int((headX - centerX) * smoothing * sensitivity_multiplier)
                target_dy = int((headY - centerY) * smoothing * sensitivity_multiplier)
                found_target = True

        if found_target:
            cv2.circle(annotated_frame, (50, 50), 10, (0, 255, 0), -1)

            if target_dx > 127: target_dx = 127
            if target_dx < -127: target_dx = -127
            if target_dy > 127: target_dy = 127
            if target_dy < -127: target_dy = -127

            if abs(target_dx) > 1 or abs(target_dy) > 1:
                try:
                    pico.write(f"{target_dx},{target_dy}\n".encode())
                except:
                    pass
        else:
            cv2.circle(annotated_frame, (50, 50), 10, (0, 0, 255), -1)
            
        cv2.imshow('Deadshot AI Vision', annotated_frame)
        # Keep window on top
        cv2.setWindowProperty('Deadshot AI Vision', cv2.WND_PROP_TOPMOST, 1)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cv2.destroyAllWindows()
pico.close()