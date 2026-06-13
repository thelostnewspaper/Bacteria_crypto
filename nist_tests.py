import numpy as np
from scipy.special import erfc, gammaincc

def frequency_monobit_test(bitstream):
    """
    1. Frequency (Monobit) Test
    Checks if the proportion of ones and zeros is approximately equal to 0.5.
    """
    n = len(bitstream)
    # Convert bits to -1 and +1
    x = [2 * int(b) - 1 for b in bitstream]
    s_n = sum(x)
    s_obs = abs(s_n) / np.sqrt(n)
    p_value = erfc(s_obs / np.sqrt(2))
    passed = p_value >= 0.01
    return p_value, passed

def frequency_block_test(bitstream, block_size=10):
    """
    2. Frequency Test within a Block
    Checks if the frequency of ones in M-bit blocks is close to M/2.
    """
    n = len(bitstream)
    M = block_size
    N = n // M
    
    if N == 0:
        return 0.0, False
        
    block_proportions = []
    for i in range(N):
        block = bitstream[i*M : (i+1)*M]
        ones_count = sum(int(b) for b in block)
        block_proportions.append(ones_count / M)
        
    chi_sq = 4 * M * sum((p - 0.5)**2 for p in block_proportions)
    # Degrees of freedom is N, regularized incomplete gamma function
    p_value = gammaincc(N / 2.0, chi_sq / 2.0)
    passed = p_value >= 0.01
    return p_value, passed

def runs_test(bitstream):
    """
    3. Runs Test
    Checks if the total number of runs of consecutive ones and zeros is random.
    """
    n = len(bitstream)
    ones_count = sum(int(b) for b in bitstream)
    pi = ones_count / n
    
    # Pre-test: if monobit test fails significantly, runs test is skipped/fails
    if abs(pi - 0.5) >= (2.0 / np.sqrt(n)):
        return 0.0, False
        
    # Count total number of runs
    v_n = 1
    for i in range(n - 1):
        if bitstream[i] != bitstream[i+1]:
            v_n += 1
            
    num = abs(v_n - 2 * n * pi * (1 - pi))
    den = 2 * np.sqrt(2 * n) * pi * (1 - pi)
    
    p_value = erfc(num / den)
    passed = p_value >= 0.01
    return p_value, passed

def longest_run_ones_8bit_test(bitstream):
    """
    4. Longest Run of Ones in a Block (M=8 block version)
    Standard test for short sequences. Checks if the distribution of the longest
    run of ones within 8-bit blocks matches theory.
    """
    n = len(bitstream)
    M = 8
    N = n // M
    
    if N < 16:
        # Requires at least 16 blocks (128 bits) for statistical validity
        return 1.0, True
        
    # Observed frequencies of longest run of ones:
    # classes: Run <= 1, Run == 2, Run == 3, Run >= 4
    counts = [0, 0, 0, 0]
    
    for i in range(N):
        block = bitstream[i*M : (i+1)*M]
        # Find longest consecutive run of ones in this block
        max_run = 0
        current_run = 0
        for b in block:
            if b == '1':
                current_run += 1
                max_run = max(max_run, current_run)
            else:
                current_run = 0
        
        # Categorize
        if max_run <= 1:
            counts[0] += 1
        elif max_run == 2:
            counts[1] += 1
        elif max_run == 3:
            counts[2] += 1
        else:
            counts[3] += 1
            
    # Theoretical probabilities for M=8
    probs = [0.2148, 0.3606, 0.2285, 0.1961]
    
    chi_sq = 0.0
    for idx in range(4):
        expected = N * probs[idx]
        chi_sq += ((counts[idx] - expected)**2) / expected
        
    # degrees of freedom = 3
    p_value = gammaincc(1.5, chi_sq / 2.0)
    passed = p_value >= 0.01
    return p_value, passed

def dft_spectral_test(bitstream):
    """
    5. Discrete Fourier Transform (Spectral) Test
    Detects periodic patterns by searching for peak spectral heights in DFT.
    """
    n = len(bitstream)
    # Convert bits to -1 and +1
    x = np.array([2 * int(b) - 1 for b in bitstream])
    
    # Compute DFT
    s = np.fft.fft(x)
    modulus = np.abs(s)[:n // 2]
    
    # 95% Peak height threshold
    threshold = np.sqrt(np.log(1 / 0.05) * n)
    
    # Expected number of peaks below threshold
    n0 = 0.95 * n / 2.0
    # Observed number of peaks below threshold
    n1 = len(np.where(modulus < threshold)[0])
    
    d = (n1 - n0) / np.sqrt(n * 0.95 * 0.05 / 4.0)
    p_value = erfc(abs(d) / np.sqrt(2))
    passed = p_value >= 0.01
    return p_value, passed

def run_nist_suite(bitstream):
    """
    Runs all 5 implemented core NIST SP 800-22 tests and returns detailed results.
    """
    results = {}
    
    p_mono, pass_mono = frequency_monobit_test(bitstream)
    results['Frequency (Monobit)'] = {'p-value': p_mono, 'result': 'PASSED' if pass_mono else 'FAILED'}
    
    p_block, pass_block = frequency_block_test(bitstream)
    results['Frequency within Block'] = {'p-value': p_block, 'result': 'PASSED' if pass_block else 'FAILED'}
    
    # Pre-check Runs test to avoid division by zero if monobit frequency is highly skewed
    try:
        p_runs, pass_runs = runs_test(bitstream)
        results['Runs'] = {'p-value': p_runs, 'result': 'PASSED' if pass_runs else 'FAILED'}
    except Exception:
        results['Runs'] = {'p-value': 0.0, 'result': 'FAILED'}
        
    p_longest, pass_longest = longest_run_ones_8bit_test(bitstream)
    results['Longest Run of Ones'] = {'p-value': p_longest, 'result': 'PASSED' if pass_longest else 'FAILED'}
    
    p_dft, pass_dft = dft_spectral_test(bitstream)
    results['DFT (Spectral)'] = {'p-value': p_dft, 'result': 'PASSED' if pass_dft else 'FAILED'}
    
    return results
