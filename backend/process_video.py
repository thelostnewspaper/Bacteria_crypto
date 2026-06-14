import sys
import os
import json
import base64
import cv2
import numpy as np

# Ensure backend folder is in path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from bacterial_trng import BacterialSteganography

def stream_video_processing(video_path, key_length=256):
    stego_system = BacterialSteganography()
    
    try:
        stego_system.load_video(video_path)
        stego_system.calculate_optical_flow()
        binary_key = stego_system.extract_entropy_key(key_length=key_length)
    except Exception as e:
        print(json.dumps({"type": "error", "message": str(e)}))
        sys.stdout.flush()
        return

    frames = stego_system.frames
    magnitudes = stego_system.motion_magnitudes
    total_transitions = len(magnitudes)

    # Stream frame transitions one by one
    for i in range(total_transitions):
        frame = frames[i]
        mag = magnitudes[i].reshape((128, 128))
        
        # 1. Encode frame as Base64 JPEG
        # Compress to JPEG to save transfer size (around 5-10KB)
        _, frame_buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        frame_b64 = base64.b64encode(frame_buf).decode('utf-8')
        
        # 2. Convert magnitude to colored heatmap (0-255 scaling) and encode as JPEG
        mag_min, mag_max = mag.min(), mag.max()
        if mag_max > mag_min:
            mag_norm = ((mag - mag_min) / (mag_max - mag_min) * 255).astype(np.uint8)
        else:
            mag_norm = np.zeros_like(mag, dtype=np.uint8)
        
        # Apply COLORMAP_HOT
        flow_color = cv2.applyColorMap(mag_norm, cv2.COLORMAP_HOT)
        _, flow_buf = cv2.imencode('.jpg', flow_color, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        flow_b64 = base64.b64encode(flow_buf).decode('utf-8')

        # Calculate how many bits to reveal at this step
        revealed_count = int(((i + 1) / total_transitions) * key_length)
        bits_revealed = binary_key[:revealed_count]
        
        bit_val = binary_key[revealed_count - 1] if revealed_count > 0 else ""

        # Emit progress update
        progress_data = {
            "type": "progress",
            "frame_index": i,
            "total_frames": len(frames),
            "frame_b64": frame_b64,
            "flow_b64": flow_b64,
            "bit": bit_val,
            "bits_revealed": bits_revealed,
            "mean_velocity": float(mag.mean())
        }
        print(json.dumps(progress_data))
        sys.stdout.flush()

    # Emit final success
    hex_key = hex(int(binary_key, 2))[2:].upper().zfill(key_length // 4)
    complete_data = {
        "type": "complete",
        "key": binary_key,
        "hex_key": hex_key
    }
    print(json.dumps(complete_data))
    sys.stdout.flush()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"type": "error", "message": "Missing video file path argument"}))
        sys.exit(1)
        
    video_file = sys.argv[1]
    k_len = 256
    if len(sys.argv) > 2:
        try:
            k_len = int(sys.argv[2])
        except ValueError:
            pass
            
    stream_video_processing(video_file, key_length=k_len)
