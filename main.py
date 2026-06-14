import os
import cv2
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from PIL import Image as PILImage
import scipy.stats
from scipy.stats import entropy
import hashlib
import json
import base64
import warnings
warnings.filterwarnings('ignore')

# Import custom modules
from bacterial_trng import (
    generate_synthetic_bacteria_video,
    create_sample_bacterial_video,
    BacterialSteganography
)
from steganography import LSBSteganography
from nist_tests import run_all_nist_tests_complete
from quality_assessment import (
    calculate_psnr,
    calculate_ssim,
    calculate_shannon_entropy,
    calculate_autocorrelation,
    calculate_chi_square,
    image_spatial_autocorrelation
)

def create_sample_cover_image(filename='cover.png'):
    if os.path.exists(filename): 
        return
    print("[Setup] Creating sample cover image...")
    size = (512, 512)
    x, y = np.meshgrid(np.linspace(0, 4*np.pi, size[0]), np.linspace(0, 4*np.pi, size[1]))
    image_data = (128 + 64 * np.sin(x) * np.cos(y) + 32 * np.random.randn(*size)).astype(np.uint8)
    PILImage.fromarray(image_data, 'L').save(filename)
    print(f"[Setup] Created cover image: {filename}")

def main():
    print("=" * 70)
    print("   BACTERIAL MOTION STEGANOGRAPHY SYSTEM (v2.0 - Enhanced Visuals)   ")
    print("=" * 70)

    # 1. Setup paths
    workspace_dir = os.path.dirname(os.path.abspath(__file__))
    video_path = os.path.join(workspace_dir, "bacteria.mp4")
    cover_path = os.path.join(workspace_dir, "cover.png")
    stego_path = os.path.join(workspace_dir, "stego.png")
    
    # 2. Ensure resources exist
    if not os.path.exists(video_path):
        create_sample_bacterial_video(video_path)
    if not os.path.exists(cover_path):
        create_sample_cover_image(cover_path)

    # 3. Load video & Calculate optical flow
    stego_system = BacterialSteganography()
    stego_system.load_video(video_path)
    stego_system.calculate_optical_flow()

    # 4. Key generation & cleanup
    main_binary_key = stego_system.extract_entropy_key(key_length=256)
    if isinstance(main_binary_key, (tuple, list)) and len(main_binary_key) > 0:
        main_binary_key = main_binary_key[0]
    
    # Print Key Info
    print("\n[Key] Generated 256-bit Cryptographic Key")
    print("=" * 65)
    print(f"Binary: {main_binary_key}")
    hex_key = hex(int(main_binary_key, 2))[2:].upper().zfill(64)
    print(f"Hex:    {hex_key}")
    print("=" * 65)

    # 5. Steganography Embedding & Extraction
    secret_message = "This is a secret message hidden using chaotic bacterial motion for cryptographic key generation."
    print(f"\n[Stego] Secret message to embed: '{secret_message}'")

    cover_array, stego_array = LSBSteganography.embed_message(cover_path, secret_message, main_binary_key, stego_path)
    extracted_message = LSBSteganography.extract_message(stego_path, main_binary_key)

    print("\n[Verification] Verification:")
    success = (extracted_message.strip() == secret_message.strip())
    print(f"   Success: {success}")
    if not success:
        print("[Warning] Extraction mismatch detected!")

    # 6. Quality and Steganalysis Assessments
    psnr_val = calculate_psnr(cover_array, stego_array)
    ssim_val = calculate_ssim(cover_array, stego_array)
    cover_entropy = calculate_shannon_entropy(cover_array)
    stego_entropy = calculate_shannon_entropy(stego_array)

    print("\n[Analysis] Stego Image Quality Assessment")
    print("=" * 60)
    print(f"  Peak Signal-to-Noise Ratio (PSNR): {psnr_val:.2f} dB")
    print(f"  Structural Similarity Index (SSIM): {ssim_val:.4f}")
    print(f"  Shannon Entropy (Cover): {cover_entropy:.4f} bits/pixel")
    print(f"  Shannon Entropy (Stego): {stego_entropy:.4f} bits/pixel")

    # Steganalysis Resistance
    cover_chi = calculate_chi_square(main_binary_key)[0] # Chi-Square on Key just for stats
    
    # Direct Chi-Square on image histograms
    def chi_square_image(image):
        hist, _ = np.histogram(image.flatten(), bins=np.arange(257))
        chi2_stat = 0.0
        for i in range(0, 255, 2):
            expected = (hist[i] + hist[i+1]) / 2.0
            if expected > 0: 
                chi2_stat += ((hist[i] - expected)**2) / expected
        return chi2_stat

    cover_chi2 = chi_square_image(cover_array)
    stego_chi2 = chi_square_image(stego_array)
    print(f"\n[Steganalysis] Chi-square statistic (Cover Image): {cover_chi2:.2f}")
    print(f"[Steganalysis] Chi-square statistic (Stego Image): {stego_chi2:.2f}")
    print(f"               (A small difference suggests high resistance to LSB steganalysis)")

    # 7. Generate Visualizations (Plots 1 to 8)
    print("\n[Plotting] Generating and saving visualization plots...")

    # Plot 1: Cover vs Stego Image
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    axes[0].imshow(cover_array, cmap='gray')
    axes[0].set_title('Original Cover Image')
    axes[0].axis('off')
    axes[1].imshow(stego_array, cmap='gray')
    axes[1].set_title('Stego Image (Message Hidden)')
    axes[1].axis('off')
    plt.suptitle('Visual Comparison', fontsize=16)
    plt.tight_layout()
    plt.savefig('plot_cover_stego.png', dpi=150)
    plt.close()

    # Plot 2: Entropy Analysis
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    all_mags = np.concatenate(stego_system.motion_magnitudes)
    sns.histplot(all_mags, bins=50, ax=axes[0], color='blue', kde=True)
    axes[0].set_title('Distribution of Motion Magnitudes')
    axes[0].set_xlabel('Optical Flow Magnitude')
    axes[0].set_ylabel('Frequency')
    sns.countplot(x=list(main_binary_key), ax=axes[1], palette=['#2ca02c', '#d62728'], order=['0', '1'])
    axes[1].set_title('Bit Distribution of Bacterial Key (0s vs 1s)')
    axes[1].set_xlabel('Bit Value')
    axes[1].set_ylabel('Count')
    plt.suptitle('Entropy Analysis', fontsize=16)
    plt.tight_layout()
    plt.savefig('plot_entropy_analysis.png', dpi=150)
    plt.close()

    # Plot 3: Difference Map
    diff_img = np.abs(cover_array.astype(float) - stego_array.astype(float))
    fig, ax = plt.subplots(figsize=(8, 8))
    im = ax.imshow(diff_img, cmap='hot')
    ax.set_title('Difference Map (Locations of Changed Bits)')
    ax.axis('off')
    plt.colorbar(im, ax=ax)
    plt.tight_layout()
    plt.savefig('plot_diff_map.png', dpi=150)
    plt.close()

    # Plot 4: LSB Plane Comparison
    cover_lsb = cover_array & 1
    stego_lsb = stego_array & 1
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    axes[0].imshow(cover_lsb, cmap='gray')
    axes[0].set_title('LSB Plane of Cover Image')
    axes[0].axis('off')
    axes[1].imshow(stego_lsb, cmap='gray')
    axes[1].set_title('LSB Plane of Stego Image')
    axes[1].axis('off')
    plt.suptitle('Comparison of Least-Significant-Bit (LSB) Planes', fontsize=16)
    plt.tight_layout()
    plt.savefig('plot_lsb_planes.png', dpi=150)
    plt.close()

    # Plot 5: Key Uniqueness Test using Video Segments
    print("\n[Uniqueness] Key Uniqueness Test (Using Segments of Video)")
    num_frames_per_segment = 100
    num_keys_to_generate = 3
    total_frames_needed = num_frames_per_segment * num_keys_to_generate

    if len(stego_system.frames) < total_frames_needed:
        print(f"[Warning] Video is too short for uniqueness test. Need {total_frames_needed} frames, got {len(stego_system.frames)}.")
    else:
        keys = []
        for i in range(num_keys_to_generate):
            start_frame = i * num_frames_per_segment
            end_frame = start_frame + num_frames_per_segment
            print(f"  Analyzing segment {i+1} (Frames {start_frame} to {end_frame-1})...")
            temp_system = BacterialSteganography()
            temp_system.frames = stego_system.frames[start_frame:end_frame]
            temp_system.calculate_optical_flow()
            new_key = temp_system.extract_entropy_key(key_length=256)
            keys.append(new_key)

        hamming_distances = []
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                dist = sum(c1 != c2 for c1, c2 in zip(keys[i], keys[j]))
                hamming_distances.append(dist)
        avg_dist = np.mean(hamming_distances)
        print(f"[Uniqueness] Average Hamming distance between keys: {avg_dist:.1f} bits (Ideal is 128)")

        plt.figure(figsize=(8, 5))
        sns.histplot(hamming_distances, bins=5, kde=True)
        plt.axvline(128, color='red', linestyle='--', label='Ideal for random keys (128)')
        plt.title('Distribution of Hamming Distances (from Real Video Segments)')
        plt.xlabel('Hamming Distance (bits)')
        plt.ylabel('Frequency')
        plt.legend()
        plt.tight_layout()
        plt.savefig('plot_hamming_dist.png', dpi=150)
        plt.close()

    # Plot 6: Video Frame Displays (First, Middle, Last and a 3x3 Grid of first 9)
    print("[Video] Rendering sample frames from video...")
    first_frame = stego_system.frames[0]
    middle_frame = stego_system.frames[len(stego_system.frames) // 2]
    last_frame = stego_system.frames[-1]

    # Create a layout that plots first/middle/last in one part and 3x3 in another, or combine them
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    axes[0].imshow(first_frame, cmap='gray')
    axes[0].set_title('First Frame (Frame 0)')
    axes[0].axis('off')
    axes[1].imshow(middle_frame, cmap='gray')
    axes[1].set_title(f'Middle Frame (Frame {len(stego_system.frames) // 2})')
    axes[1].axis('off')
    axes[2].imshow(last_frame, cmap='gray')
    axes[2].set_title(f'Last Frame (Frame {len(stego_system.frames) - 1})')
    axes[2].axis('off')
    plt.suptitle('Sample Frames from Video Sequence', fontsize=16)
    plt.tight_layout()
    plt.savefig('plot_sample_frames.png', dpi=150)
    plt.close()

    # Render first 9 frames in a grid
    fig, axes = plt.subplots(3, 3, figsize=(10, 10))
    for idx, ax in enumerate(axes.flat):
        if idx < len(stego_system.frames) and idx < 9:
            ax.imshow(stego_system.frames[idx], cmap='gray')
            ax.set_title(f'Frame {idx}')
            ax.axis('off')
        else:
            ax.axis('off')
    plt.suptitle('First 9 Frames Grid', fontsize=16)
    plt.tight_layout()
    plt.savefig('plot_sample_frames_grid.png', dpi=150)
    plt.close()

    # Plot 7: Fragility to Attacks
    print("[Attacks] Simulating attacks (JPEG Compression & Gaussian Noise)...")
    stego_pil = PILImage.fromarray(stego_array)
    stego_pil.save('stego_compressed.jpg', 'JPEG', quality=75)
    compressed_img = np.array(PILImage.open('stego_compressed.jpg').convert('L'))
    if os.path.exists('stego_compressed.jpg'):
        os.remove('stego_compressed.jpg')

    noise = np.random.normal(0, 15, stego_array.shape)
    noisy_img = np.clip(stego_array.astype(float) + noise, 0, 255).astype(np.uint8)

    # Attempt extraction from attacked images (should fail or have errors)
    try:
        temp_comp_path = 'stego_temp_comp.png'
        PILImage.fromarray(compressed_img).save(temp_comp_path)
        extract_compressed = LSBSteganography.extract_message(temp_comp_path, main_binary_key)
        os.remove(temp_comp_path)
        print(f"   * Compressed Extraction: '{extract_compressed[:30]}...'")
    except Exception as e:
        print(f"   * Extraction from JPEG compressed image failed as expected: {e}")

    try:
        temp_noisy_path = 'stego_temp_noisy.png'
        PILImage.fromarray(noisy_img).save(temp_noisy_path)
        extract_noisy = LSBSteganography.extract_message(temp_noisy_path, main_binary_key)
        os.remove(temp_noisy_path)
        print(f"   * Noisy Extraction: '{extract_noisy[:30]}...'")
    except Exception as e:
        print(f"   * Extraction from noisy image failed as expected: {e}")

    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    # Row 1: Compression Attack
    axes[0, 0].imshow(stego_array, cmap='gray')
    axes[0, 0].set_title('Original Stego Image')
    axes[0, 1].imshow(compressed_img, cmap='gray')
    axes[0, 1].set_title('After JPEG Compression (q=75)')
    im_comp = axes[0, 2].imshow(np.abs(stego_array.astype(float) - compressed_img.astype(float)), cmap='hot')
    axes[0, 2].set_title('Difference Map (Compression)')
    # Row 2: Noise Attack
    axes[1, 0].imshow(stego_array, cmap='gray')
    axes[1, 0].set_title('Original Stego Image')
    axes[1, 1].imshow(noisy_img, cmap='gray')
    axes[1, 1].set_title('After Gaussian Noise (sigma=15)')
    im_noise = axes[1, 2].imshow(np.abs(stego_array.astype(float) - noisy_img.astype(float)), cmap='hot')
    axes[1, 2].set_title('Difference Map (Noise)')
    for ax in axes.flat: 
        ax.axis('off')
    plt.suptitle('LSB Steganography Fragility to Attacks', fontsize=18)
    plt.tight_layout()
    plt.savefig('plot_fragility.png', dpi=150)
    plt.close()

    # Plot 8: Advanced Motion Analysis
    print("[Motion] Computing advanced motion analysis visualizations...")
    frame1, frame2 = stego_system.frames[0], stego_system.frames[1]
    flow = cv2.calcOpticalFlowFarneback(frame1, frame2, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    axes[0].imshow(frame1, cmap='gray')
    axes[0].set_title('Original Frame (t)')
    im1 = axes[1].imshow(magnitude, cmap='hot')
    axes[1].set_title('Motion Magnitude')
    fig.colorbar(im1, ax=axes[1], shrink=0.8)
    step = 10
    y, x = np.mgrid[step//2:frame1.shape[0]:step, step//2:frame1.shape[1]:step]
    u, v = flow[y, x, 0], flow[y, x, 1]
    axes[2].imshow(frame1, cmap='gray', alpha=0.7)
    axes[2].quiver(x, y, u, v, color='cyan', headwidth=3, scale=40, alpha=0.8)
    axes[2].set_title('Motion Vector Field')
    for ax in axes: 
        ax.axis('off')
    plt.suptitle('Advanced Motion Analysis (Optical Flow & Vectors)', fontsize=16)
    plt.tight_layout()
    plt.savefig('plot_motion_analysis.png', dpi=150)
    plt.close()

    print("[Plotting] All plots saved successfully in workspace!")

    # 8. Large-scale Bitstream Generation (1M+ bits)
    print("\n" + "=" * 50)
    print("[TRNG] GENERATING 1,024,000-BIT ENTROPY STREAM FOR NIST TESTING")
    print("=" * 50)
    num_keys_needed = 4000  # 4000 keys * 256 bits/key = 1,024,000 bits
    print(f"[Warning] Looping synthetic video frames to generate {num_keys_needed * 256:,} bits.")
    
    all_bits = ""
    total_available_frames = len(stego_system.frames)

    for i in range(num_keys_needed):
        frame_index_1 = i % total_available_frames
        frame_index_2 = (i + 1) % total_available_frames

        frame_pair = [
            stego_system.frames[frame_index_1],
            stego_system.frames[frame_index_2]
        ]

        temp_system = BacterialSteganography()
        temp_system.frames = frame_pair
        temp_system.calculate_optical_flow()
        
        # Extract full 256 bits from each pair comparison
        key_chunk = temp_system.extract_entropy_key(key_length=256)
        all_bits += key_chunk

    bitstream_file = 'bacterial_data_looped_fast.txt'
    with open(bitstream_file, 'w') as f:
        f.write(all_bits)
    print(f"[TRNG] Successfully saved {len(all_bits):,} bits to '{bitstream_file}'")

    # 9. Run Full 15-test NIST Suite on the generated bitstream
    print("\n" + "=" * 70)
    print("                 NIST SP 800-22 TEST SUITE RESULTS                  ")
    print("=" * 70)
    nist_results = run_all_nist_tests_complete(all_bits)

    print("\n" + "=" * 75)
    print(f"{'Test Name':<30} | {'P-Value(s)':<25} | {'Result'}")
    print("=" * 75)
    for res in nist_results:
        name = res.get('name', 'Unknown')
        if 'error' in res:
            print(f"{name:<30} | {'ERROR':<25} | {res['error']}")
        else:
            status = "PASSED" if res.get('pass', False) else "FAILED"
            p_value_info = ""
            if 'p_value' in res:
                p_value_info = f"{res['p_value']:.6f}"
            elif 'p_values' in res:
                p_value_info = f"{len(res['p_values'])} p-vals (min={min(res['p_values']):.4f})"
            elif 'p_value_1' in res:
                p_value_info = f"P1={res['p_value_1']:.4f}, P2={res['p_value_2']:.4f}"

            print(f"{name:<30} | {p_value_info:<25} | {status}")
    print("=" * 75)
    print("[Success] Pipeline run completed successfully.")

if __name__ == "__main__":
    main()
