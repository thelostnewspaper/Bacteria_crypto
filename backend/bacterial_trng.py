import sys
import cv2
import numpy as np
import hashlib
from scipy.stats import skew, kurtosis

def generate_synthetic_bacteria_video(output_path, num_frames=300, num_particles=20, width=128, height=128):
    """
    Generates a synthetic video simulating chaotic bacterial motion under a microscope
    to allow local/offline validation of the TRNG pipeline.
    """
    print(f"[TRNG] Generating synthetic bacteria video: {output_path} ({num_frames} frames)", file=sys.stderr, flush=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, 30.0, (width, height), False)

    # Initialize particle states: [x, y, vx, vy, radius, intensity]
    particles = []
    for _ in range(num_particles):
        particles.append({
            'x': np.random.uniform(10, width - 10),
            'y': np.random.uniform(10, height - 10),
            'vx': np.random.uniform(-1.5, 1.5),
            'vy': np.random.uniform(-1.5, 1.5),
            'radius': np.random.randint(2, 5),
            'intensity': np.random.randint(180, 240)
        })

    for frame_idx in range(num_frames):
        # Create a noisy background (simulating microscope lighting/noise)
        frame = np.random.normal(50, 5, (height, width)).astype(np.uint8)
        frame = np.clip(frame, 0, 255)

        for p in particles:
            # Chaotic update: constant velocity + Brownian noise
            p['vx'] += np.random.normal(0, 0.4)
            p['vy'] += np.random.normal(0, 0.4)
            
            # Limit maximum velocity to prevent unrealistically fast motion
            p['vx'] = np.clip(p['vx'], -3, 3)
            p['vy'] = np.clip(p['vy'], -3, 3)
            
            p['x'] += p['vx']
            p['y'] += p['vy']

            # Bounce off walls
            if p['x'] < 5 or p['x'] > width - 5:
                p['vx'] *= -1
                p['x'] = np.clip(p['x'], 5, width - 5)
            if p['y'] < 5 or p['y'] > height - 5:
                p['vy'] *= -1
                p['y'] = np.clip(p['y'], 5, height - 5)

            # Draw particle as a soft blob (simulating depth/focus)
            x_int, y_int = int(p['x']), int(p['y'])
            r = p['radius']
            for dy in range(-r, r+1):
                for dx in range(-r, r+1):
                    dist_sq = dx*dx + dy*dy
                    if dist_sq <= r*r:
                        ny, nx = y_int + dy, x_int + dx
                        if 0 <= ny < height and 0 <= nx < width:
                            # Distance falloff
                            factor = 1.0 - (dist_sq / (r*r + 0.1))
                            intensity_contrib = int(p['intensity'] * factor)
                            frame[ny, nx] = min(255, frame[ny, nx] + intensity_contrib)

        # Apply a mild blur to smooth the particles
        frame = cv2.GaussianBlur(frame, (3, 3), 0)
        out.write(frame)

    out.release()
    print("[TRNG] Synthetic video generation complete.", file=sys.stderr, flush=True)

def create_sample_bacterial_video(filename='bacteria.mp4'):
    """Wrapper function to create default bacteria.mp4 video file."""
    generate_synthetic_bacteria_video(filename, num_frames=300, num_particles=20)

class BacterialSteganography:
    def __init__(self):
        self.frames = []
        self.motion_magnitudes = []
        self.binary_key = None

    def load_video(self, video_path):
        print(f"[TRNG] Loading video: {video_path}", file=sys.stderr, flush=True)
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened(): 
            raise ValueError(f"Could not open video: {video_path}")
        self.frames = []
        while True:
            ret, frame = cap.read()
            if not ret: 
                break
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            self.frames.append(cv2.resize(gray_frame, (128, 128)))
        cap.release()
        print(f"[TRNG] Loaded {len(self.frames)} frames, resized to 128x128", file=sys.stderr, flush=True)

    def calculate_optical_flow(self):
        print("[TRNG] Calculating optical flow...", file=sys.stderr, flush=True)
        if len(self.frames) < 2: 
            raise ValueError("Need at least 2 frames")
        self.motion_magnitudes = []
        for i in range(len(self.frames) - 1):
            flow = cv2.calcOpticalFlowFarneback(self.frames[i], self.frames[i+1], None, 0.5, 3, 15, 3, 5, 1.2, 0)
            magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
            self.motion_magnitudes.append(magnitude.flatten())
        print(f"[TRNG] Calculated optical flow for {len(self.motion_magnitudes)} frame pairs", file=sys.stderr, flush=True)

    def extract_entropy_key(self, key_length=256):
        """
        NEW, more sensitive key generation algorithm.
        It generates each bit by comparing random sub-samples of the motion data.
        """
        print(f"[TRNG] Extracting {key_length}-bit entropy key using a more sensitive method...", file=sys.stderr, flush=True)
        all_magnitudes = np.concatenate(self.motion_magnitudes)

        if len(all_magnitudes) < key_length * 20:
            raise ValueError(f"Not enough motion data (needed {key_length * 20}, got {len(all_magnitudes)}) to generate a reliable key.")

        # Seed the sampling process deterministically for reproducibility FOR A GIVEN SEGMENT
        seed_value = int(np.mean(all_magnitudes) * 1e7)
        np.random.seed(seed_value)

        binary_key = ""
        chunk_size = 20 # Size of the data chunks to compare

        for _ in range(key_length):
            # Randomly select starting points for two non-overlapping chunks
            idx1 = np.random.randint(0, len(all_magnitudes) - chunk_size)
            idx2 = np.random.randint(0, len(all_magnitudes) - chunk_size)
            while abs(idx1 - idx2) < chunk_size:
                idx2 = np.random.randint(0, len(all_magnitudes) - chunk_size)

            chunk1 = all_magnitudes[idx1 : idx1 + chunk_size]
            chunk2 = all_magnitudes[idx2 : idx2 + chunk_size]

            # Compare the means of the chunks to generate a bit
            if np.mean(chunk1) > np.mean(chunk2):
                binary_key += '1'
            else:
                binary_key += '0'

        self.binary_key = binary_key
        print(f"[TRNG] Generated {len(self.binary_key)}-bit binary key.", file=sys.stderr, flush=True)
        return self.binary_key
