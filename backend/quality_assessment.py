import numpy as np
import cv2
from scipy.stats import chi2
from scipy.special import gammaincc
from skimage.metrics import structural_similarity as ssim

def calculate_psnr(cover, stego):
    """
    Calculates the Peak Signal-to-Noise Ratio (PSNR) between cover and stego images.
    PSNR = 10 * log10(MAX_I^2 / MSE)
    """
    cover = cover.astype(np.float64)
    stego = stego.astype(np.float64)
    
    mse = np.mean((cover - stego) ** 2)
    if mse == 0:
        return float('inf')
        
    max_pixel = 255.0
    psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
    return psnr

def calculate_ssim(cover, stego):
    """
    Calculates the Structural Similarity Index (SSIM) between cover and stego images.
    """
    # Grayscale image assumed.
    return ssim(cover, stego, data_range=255.0)

def calculate_shannon_entropy(image):
    """
    Calculates the Shannon entropy of the pixel intensity distribution of an image.
    H(X) = -sum(p(x) * log2(p(x)))
    """
    hist, _ = np.histogram(image.ravel(), bins=256, range=(0, 256))
    prob = hist / hist.sum()
    # Filter out zero probabilities to avoid log2(0)
    prob = prob[prob > 0]
    entropy = -np.sum(prob * np.log2(prob))
    return entropy

def calculate_autocorrelation(bitstream, max_lag=10):
    """
    Calculates the autocorrelation coefficients of a 1D sequence (such as a random bitstream)
    for lags up to max_lag.
    R(k) = E[(X_t - mu)*(X_{t+k} - mu)] / sigma^2
    """
    # Convert bitstream of characters '0'/'1' to numpy float array
    x = np.array([float(b) for b in bitstream])
    n = len(x)
    
    if n <= max_lag:
        raise ValueError(f"Bitstream length ({n}) must be greater than max_lag ({max_lag}).")
        
    mean = np.mean(x)
    var = np.var(x)
    
    if var == 0:
        return [0.0] * max_lag
        
    x_demean = x - mean
    autocorr = []
    
    for lag in range(1, max_lag + 1):
        cov = np.mean(x_demean[:-lag] * x_demean[lag:])
        r_k = cov / var
        autocorr.append(r_k)
        
    return autocorr

def calculate_chi_square(bitstream):
    """
    Performs a Chi-Square goodness-of-fit test on the bitstream.
    To make it statistically robust, we group the bits into 4-bit nibbles (16 categories)
    and test if they are uniformly distributed.
    """
    n = len(bitstream)
    # Block size of 4 bits (16 states)
    k = 4
    num_bins = 2**k
    N = n // k
    
    if N < 5 * num_bins:
        # Fall back to 2-bit blocks (4 bins) or 1-bit blocks (2 bins) if the stream is too short
        if n >= 20:
            k = 2
            num_bins = 4
            N = n // k
        else:
            k = 1
            num_bins = 2
            N = n
            
    # Parse blocks into values
    counts = np.zeros(num_bins)
    for i in range(N):
        block = bitstream[i*k : (i+1)*k]
        val = int(block, 2)
        counts[val] += 1
        
    # Expected uniform frequency
    expected = N / num_bins
    
    # Chi-square statistic
    chi_sq = np.sum((counts - expected) ** 2) / expected
    df = num_bins - 1
    
    # Calculate p-value (right-tailed probability of Chi-Square distribution)
    # gammaincc(df/2, chi_sq/2) is equivalent to 1 - chi2.cdf(chi_sq, df)
    p_value = gammaincc(df / 2.0, chi_sq / 2.0)
    passed = p_value >= 0.01
    
    return chi_sq, p_value, passed

def image_spatial_autocorrelation(image, max_lag=5):
    """
    Calculates the 2D spatial autocorrelation of an image along horizontal and vertical directions.
    This helps measure texture and correlation properties of pixel intensities.
    """
    h, w = image.shape
    image_normalized = (image.astype(np.float64) - np.mean(image)) / (np.std(image) + 1e-10)
    
    h_corr = []
    v_corr = []
    
    for lag in range(1, max_lag + 1):
        # Horizontal shift autocorrelation
        cov_h = np.mean(image_normalized[:, :-lag] * image_normalized[:, lag:])
        h_corr.append(cov_h)
        
        # Vertical shift autocorrelation
        cov_v = np.mean(image_normalized[:-lag, :] * image_normalized[lag:, :])
        v_corr.append(cov_v)
        
    return h_corr, v_corr
