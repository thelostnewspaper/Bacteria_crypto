# Chaotic Bacterial Motion TRNG & LSB Steganography Pipeline

This repository implements a high-performance, biochemically inspired cybersecurity pipeline containing a **True Random Number Generator (TRNG)** driven by microscopic bacterial chaos, coupled with **Key-Seeded Least Significant Bit (LSB) Steganography** and full statistical validation suites (NIST SP 800-22, Chi-Square, PSNR, SSIM, and Autocorrelation).

---

## Features

1. **Microscopic Chaotic Entropy Source (TRNG)**:
   - Processes microscopic video frames (or synthetic video representing Brownian particle movement).
   - Computes dense optical flow fields using OpenCV's Farneback algorithm to capture velocity magnitudes.
   - Extracts four higher-order statistical moments (Mean, Standard Deviation, Skewness, Kurtosis) of the movement.
   - Generates a cryptographically strong statistical seed via SHA-256 hashing.
   - Extracts random bits via dynamic pairwise comparison of randomly selected spatial-temporal magnitude chunks.

2. **Key-Seeded LSB Steganography**:
   - Embeds a string payload into cover image pixels.
   - Determines pixel embedding locations pseudo-randomly using a random generator seeded by the 512-bit TRNG key.
   - Preserves high image fidelity with random coordinate distribution to prevent localized visual anomalies.
   - Extracts message payloads using the same key and validates byte integrity.

3. **Validation & Assessment Engine**:
   - **NIST SP 800-22 Suite**: Frequency (Monobit), Frequency within Block, Runs, Longest Run of Ones, and Discrete Fourier Transform (Spectral) tests.
   - **Goodness-of-Fit**: Chi-Square nibble-level (4-bit block) uniformity test.
   - **Autocorrelation**: 1D key correlation at multiple lags to verify lack of temporal correlation.
   - **Stego Quality**: PSNR (Peak Signal-to-Noise Ratio), SSIM (Structural Similarity Index), Shannon Entropy, and 2D spatial autocorrelation comparisons between cover and stego images.

---

## Installation & Setup

Ensure Python 3.8+ is installed on your system.

1. Clone the repository:
   ```bash
   git clone https://github.com/thelostnewspaper/Bacteria_crypto.git
   cd Bacteria_crypto
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Usage

Run the main pipeline script:
```bash
python main.py
```

This script will:
- Generate a synthetic chaotic motion video (`bacteria0.mp4`) if none exists.
- Perform TRNG key extraction (512-bit key).
- Embed a secret message into the cover image (`cover.png`) and output the stego image (`stego.png`).
- Validate extraction correctness.
- Run the full suite of NIST tests, Chi-Square test, and quality assessments.
- Save validation plots (frame samples, histograms, autocorrelation plots) as `validation_results.png`.
