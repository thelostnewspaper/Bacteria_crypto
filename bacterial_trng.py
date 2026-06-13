import cv2
import numpy as np
import hashlib
from scipy.stats import skew, kurtosis

def generate_synthetic_bacteria_video(output_path, num_frames=150, num_particles=15, width=128, height=128):
    """
    Generates a synthetic video simulating chaotic bacterial motion under a microscope
    to allow local/offline validation of the TRNG pipeline.
    """
    print(f"[TRNG] Generating synthetic bacteria video: {output_path}")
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
    print("[TRNG] Synthetic video generation complete.")

def extract_frames(video_path):
    """
    Extracts, grayscales, and resizes frames to 128x128 from the source video.
    """
    print(f"[TRNG] Extracting frames from {video_path}...")
    cap = cv2.VideoCapture(video_path)
    frames = []
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        # Convert to grayscale and resize
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, (128, 128))
        frames.append(resized)
        
    cap.release()
    print(f"[TRNG] Extracted {len(frames)} frames successfully.")
    return frames

def compute_farneback_optical_flow(frames):
    """
    Computes dense optical flow between successive frame pairs using the Farneback algorithm.
    Returns a list of flattened motion magnitude fields.
    """
    print("[TRNG] Computing Farneback optical flow...")
    magnitudes = []
    
    for i in range(len(frames) - 1):
        prev_frame = frames[i]
        next_frame = frames[i + 1]
        
        # Calculate optical flow field
        flow = cv2.calcOpticalFlowFarneback(
            prev_frame, next_frame, None,
            pyr_scale=0.5, levels=3, winsize=15,
            iterations=3, poly_n=5, poly_sigma=1.2, flags=0
        )
        
        # u: flow[..., 0], v: flow[..., 1]
        u = flow[..., 0]
        v = flow[..., 1]
        
        # Magnitude field
        mag = np.sqrt(u**2 + v**2)
        magnitudes.append(mag.flatten())
        
    print(f"[TRNG] Calculated optical flow magnitude arrays for {len(magnitudes)} frame transitions.")
    return magnitudes

def generate_statistical_seed(magnitudes):
    """
    Extracts statistical features from the concatenated motion magnitudes
    and hashes them using SHA-256 to create a secure starting seed.
    """
    print("[TRNG] Generating statistical seed...")
    all_mags = np.concatenate(magnitudes)
    
    mean_val = np.mean(all_mags)
    std_val = np.std(all_mags)
    skew_val = skew(all_mags)
    kurtosis_val = kurtosis(all_mags)
    
    stats_string = f"{mean_val:.10f},{std_val:.10f},{skew_val:.10f},{kurtosis_val:.10f}"
    print(f"[TRNG] Statistical metrics calculated: {stats_string}")
    
    # Secure hash
    hasher = hashlib.sha256()
    hasher.update(stats_string.encode('utf-8'))
    seed_bytes = hasher.digest()
    
    print(f"[TRNG] Seed generated (SHA-256 hash): {seed_bytes.hex()}")
    return seed_bytes, all_mags

def generate_random_keys(seed, all_mags, key_len_bits=256):
    """
    Generates a cryptographically strong random key of length key_len_bits
    by comparing means of random chunks in the entropy pool.
    """
    # Seed NumPy random generator using seed modulo 2^32
    seed_int = int.from_bytes(seed, byteorder='big') % (2**32)
    np.random.seed(seed_int)
    
    bitstream = []
    chunk_size = 20
    num_mags = len(all_mags)
    
    # Need to select 2 random non-overlapping chunks per bit
    for bit_idx in range(key_len_bits):
        # Select random start positions for chunk 1 and chunk 2
        p1 = np.random.randint(0, num_mags - chunk_size)
        p2 = np.random.randint(0, num_mags - chunk_size)
        
        # Ensure chunks do not overlap
        while abs(p1 - p2) < chunk_size:
            p2 = np.random.randint(0, num_mags - chunk_size)
            
        c1 = all_mags[p1 : p1 + chunk_size]
        c2 = all_mags[p2 : p2 + chunk_size]
        
        # Chunk comparison bit extraction
        if np.mean(c1) > np.mean(c2):
            bitstream.append("1")
        else:
            bitstream.append("0")
            
    key_string = "".join(bitstream)
    print(f"[TRNG] Generated {key_len_bits}-bit key.")
    return key_string
