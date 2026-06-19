import cv2
import os

# Use the full path to be 100% sure
video_path = r"C:/Users/galds/OneDrive\Desktop/Filips_intrusive_thoughts_folder=fitf/deadShotCheat_pico_ai/aiVideoFootage.mp4" 
output_folder = "deadshot_images"
interval_seconds = 2  

if not os.path.exists(output_folder):
    os.makedirs(output_folder)

cap = cv2.VideoCapture(video_path)

# --- DEBUG CHECK ---
if not cap.isOpened():
    print(f"ERROR: Could not open video file at {video_path}")
    print("Check if the file name is spelled exactly right and includes .mp4")
    exit()
# --------------------

fps = cap.get(cv2.CAP_PROP_FPS)
if fps == 0: # Avoid division by zero if metadata is missing
    fps = 30
interval_frames = int(fps * interval_seconds)

frame_count = 0
saved_count = 0

print("Starting extraction... please wait.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break
    
    if frame_count % interval_frames == 0:
        h, w, _ = frame.shape
        center_x, center_y = w // 2, h // 2
        
        # This keeps the center 640x640 area
        # If your game is 1080p, this is perfect.
        crop = frame[max(0, center_y-320):min(h, center_y+320), 
                     max(0, center_x-320):min(w, center_x+320)]
        
        cv2.imwrite(f"{output_folder}/frame_{saved_count}.jpg", crop)
        saved_count += 1
        
    frame_count += 1

cap.release()
print(f"Success! {saved_count} images saved to the folder: {output_folder}")