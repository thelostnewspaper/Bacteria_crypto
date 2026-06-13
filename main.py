import os
import shutil
import cv2
import numpy as np
import matplotlib.pyplot as plt

# Import custom modules
from bacterial_trng import (
    generate_synthetic_bacteria_video,
    extract_frames,
    compute_farneback_optical_flow,
    generate_statistical_seed,
    generate_random_keys
)
from steganography import embed_message, extract_message
from nist_tests import run_nist_suite
from quality_assessment import (
    calculate_psnr,
    calculate_ssim,
    calculate_shannon_entropy,
    calculate_autocorrelation,
    calculate_chi_square,
    image_spatial_autocorrelation
)

def format_p_value(p_val):
    if p_val < 0.001:
        return f"{p_val:.2e}"
    return f"{p_val:.4f}"

def main():
    print("=" * 70)
    print("   DTU COMPUTER SCIENCE - CHAOTIC BACTERIAL MOTION TRNG & STEGO   ")
    print("=" * 70)
    
    # Paths configuration
    workspace_dir = os.path.dirname(os.path.abspath(__file__))
    video_path = os.path.join(workspace_dir, "bacteria0.mp4")
    cover_path = os.path.join(workspace_dir, "cover.png")
    stego_path = os.path.join(workspace_dir, "stego.png")
    plot_path = os.path.join(workspace_dir, "validation_results.png")
    
    # Image source from artifact generator (fallback if not copied)
    artifact_img_src = r"C:\Users\Arif Fayaz Khan\.gemini\antigravity-ide\brain\feaf129c-c13d-4b3c-834d-ca7170f5e166\cell_cover_1781375634611.png"
    
    # 1. Generate/Ensure video exists
    if not os.path.exists(video_path):
        generate_synthetic_bacteria_video(video_path, num_frames=180, num_particles=20)
    
    # 2. Extract entropy and generate TRNG key
    frames = extract_frames(video_path)
    if len(frames) < 2:
        print("[Error] Not enough frames to compute optical flow.")
        return
        
    magnitudes = compute_farneback_optical_flow(frames)
    seed_bytes, all_mags = generate_statistical_seed(magnitudes)
    
    # Generate 512-bit key to have plenty of bits for statistical tests and stego seed
    key_bits_len = 512
    key_binary = generate_random_keys(seed_bytes, all_mags, key_len_bits=key_bits_len)
    key_hex = hex(int(key_binary, 2))[2:].zfill(key_bits_len // 4)
    print(f"[TRNG] Hex Key ({key_bits_len} bits):\n  {key_hex[:64]}...\n  ...{key_hex[-64:]}")
    
    # 3. Setup cover image
    if not os.path.exists(cover_path):
        if os.path.exists(artifact_img_src):
            print(f"[Setup] Copying premium generated cover image from artifacts...")
            try:
                shutil.copy(artifact_img_src, cover_path)
            except Exception as e:
                print(f"[Warning] Failed to copy artifact image: {e}. Generating synthetic cover.")
        
        # Fallback synthetic cover image (gradient + mild noise)
        if not os.path.exists(cover_path):
            print("[Setup] Generating synthetic grayscale cover image...")
            # Create a 512x512 gradient cover image
            y, x = np.mgrid[0:512, 0:512]
            cover_data = (127 + 60 * np.sin(x / 30.0) + 60 * np.cos(y / 40.0)).astype(np.uint8)
            # Add some high-frequency detail noise
            noise = np.random.normal(0, 5, cover_data.shape).astype(np.int16)
            cover_data = np.clip(cover_data + noise, 0, 255).astype(np.uint8)
            cv2.imwrite(cover_path, cover_data)
            
    # Read cover image
    cover = cv2.imread(cover_path, cv2.IMREAD_GRAYSCALE)
    if cover is None:
        print(f"[Error] Failed to load cover image from {cover_path}")
        return
        
    # 4. Embed secret message using the TRNG key
    secret_message = (
        f"DTU MSc CSE - Advanced Cyber Security Lab. "
        f"Verified Chaotic Bacterial Motion TRNG & LSB Stego Pipeline. "
        f"Key signature hash: {hash(key_binary)}"
    )
    print(f"[Stego] Secret message to embed: \"{secret_message}\"")
    embed_message(cover_path, stego_path, key_binary, secret_message)
    
    # 5. Extract message using key to verify correctness
    extracted_message = extract_message(stego_path, key_binary, max_msg_chars=500)
    print(f"[Stego] Extracted message: \"{extracted_message}\"")
    
    assert secret_message == extracted_message, "Extraction failed! Message mismatch."
    print("[Stego] Message integrity verified successfully (Hamming distance = 0).")
    
    # 6. Quality Assessment
    stego = cv2.imread(stego_path, cv2.IMREAD_GRAYSCALE)
    psnr_val = calculate_psnr(cover, stego)
    ssim_val = calculate_ssim(cover, stego)
    entropy_cover = calculate_shannon_entropy(cover)
    entropy_stego = calculate_shannon_entropy(stego)
    
    # Spatial Autocorrelation for images (lag 1 to 5)
    cov_h_c, cov_v_c = image_spatial_autocorrelation(cover, max_lag=5)
    cov_h_s, cov_v_s = image_spatial_autocorrelation(stego, max_lag=5)
    
    # 7. NIST Statistical Validation on the TRNG key
    print("\n" + "=" * 50)
    print("           NIST SP 800-22 TEST SUITE RESULTS          ")
    print("=" * 50)
    nist_results = run_nist_suite(key_binary)
    for test_name, res in nist_results.items():
        p_val_str = format_p_value(res['p-value'])
        print(f" - {test_name:<30}: p-value = {p_val_str:<12} | Result: {res['result']}")
    print("=" * 50)
    
    # Chi-Square goodness-of-fit on key
    chi_stat, chi_pval, chi_passed = calculate_chi_square(key_binary)
    print(f" - Chi-Square (Nibble Uniformity) : p-value = {format_p_value(chi_pval):<12} | Result: {'PASSED' if chi_passed else 'FAILED'}")
    
    # Autocorrelation of key
    key_autocorr = calculate_autocorrelation(key_binary, max_lag=10)
    print(f" - Key Autocorr (Lag 1)           : coefficient = {key_autocorr[0]:.4f}")
    
    # Print Image Quality metrics
    print("\n" + "=" * 50)
    print("               IMAGE QUALITY METRICS                  ")
    print("=" * 50)
    print(f" - Peak Signal-to-Noise Ratio (PSNR)  : {psnr_val:.2f} dB (Typical target: >38 dB)")
    print(f" - Structural Similarity Index (SSIM) : {ssim_val:.6f} (Typical target: >0.95)")
    print(f" - Shannon Entropy (Cover Image)      : {entropy_cover:.4f} bits/pixel")
    print(f" - Shannon Entropy (Stego Image)      : {entropy_stego:.4f} bits/pixel")
    print(f" - Spatial Autocorrelation comparison (Cover vs Stego):")
    print(f"   * Horizontal Lag 1                 : {cov_h_c[0]:.6f} vs {cov_h_s[0]:.6f}")
    print(f"   * Vertical Lag 1                   : {cov_v_c[0]:.6f} vs {cov_v_s[0]:.6f}")
    print("=" * 50)
    
    # 8. Plot and Save Validation Figures
    print(f"[Plotting] Generating analysis plot: {plot_path}")
    fig, axs = plt.subplots(2, 3, figsize=(15, 10))
    
    # Plot frame 1
    axs[0, 0].imshow(frames[0], cmap='gray')
    axs[0, 0].set_title("Synthetic Bacteria Frame 1")
    axs[0, 0].axis('off')
    
    # Plot frame 90 (middle of sequence)
    mid_idx = len(frames) // 2
    axs[0, 1].imshow(frames[mid_idx], cmap='gray')
    axs[0, 1].set_title(f"Synthetic Bacteria Frame {mid_idx}")
    axs[0, 1].axis('off')
    
    # Plot optical flow magnitudes histogram
    axs[0, 2].hist(all_mags, bins=50, color='teal', alpha=0.7)
    axs[0, 2].set_title("Optical Flow Magnitude Distribution")
    axs[0, 2].set_xlabel("Velocity Magnitude")
    axs[0, 2].set_ylabel("Frequency")
    
    # Plot cover image
    axs[1, 0].imshow(cover, cmap='gray')
    axs[1, 0].set_title(f"Cover Image (Entropy: {entropy_cover:.2f})")
    axs[1, 0].axis('off')
    
    # Plot stego image
    axs[1, 1].imshow(stego, cmap='gray')
    axs[1, 1].set_title(f"Stego Image (PSNR: {psnr_val:.2f} dB)")
    axs[1, 1].axis('off')
    
    # Plot key autocorrelation lag graph
    lags = list(range(1, 11))
    axs[1, 2].stem(lags, key_autocorr, basefmt=" ")
    axs[1, 2].axhline(0, color='black', linewidth=0.5)
    # 95% confidence bounds for white noise (1.96 / sqrt(N))
    conf_bound = 1.96 / np.sqrt(len(key_binary))
    axs[1, 2].axhline(conf_bound, color='red', linestyle='--', label='95% Conf. Bounds')
    axs[1, 2].axhline(-conf_bound, color='red', linestyle='--')
    axs[1, 2].set_title("TRNG Key Autocorrelation")
    axs[1, 2].set_xlabel("Lag")
    axs[1, 2].set_ylabel("Autocorrelation")
    axs[1, 2].legend()
    
    plt.tight_layout()
    plt.savefig(plot_path, dpi=150)
    plt.close()
    print("[Plotting] Plot saved successfully.")
    print("=" * 70)
    print("               PIPELINE RUN COMPLETED SUCCESSFULLY            ")
    print("=" * 70)

if __name__ == "__main__":
    main()
