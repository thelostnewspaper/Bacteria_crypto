import math

def repetition_count_test(bits, threshold=30):
    """
    FIPS 140-3 Repetition Count Test (RCT) for binary streams.
    Detects if the entropy source is stuck and outputs a continuous run of identical bits.
    Default threshold for binary output is 30 bits.
    """
    if not bits:
        return {"pass": False, "max_run": 0, "threshold": threshold}
    
    max_run = 1
    current_run = 1
    for i in range(1, len(bits)):
        if bits[i] == bits[i-1]:
            current_run += 1
            if current_run > max_run:
                max_run = current_run
        else:
            current_run = 1
            
    return {
        "pass": max_run < threshold,
        "max_run": max_run,
        "threshold": threshold
    }

def adaptive_proportion_test(bits):
    """
    FIPS 140-3 Adaptive Proportion Test (APT) adapted to the key length.
    Detects if one bit symbol is overly dominant.
    Threshold is calculated dynamically based on a binomial distribution false-positive rate < 2^-20.
    """
    n = len(bits)
    if n == 0:
        return {"pass": False, "max_count": 0, "threshold": 0, "window_size": 0}
        
    mean = n * 0.5
    stddev = math.sqrt(n * 0.25)
    # Cutoff corresponding to ~4.75 standard deviations (false-positive probability < 2^-20)
    cutoff = int(mean + 4.75 * stddev)
    
    ones = bits.count('1')
    zeros = n - ones
    max_count = max(ones, zeros)
    
    return {
        "pass": max_count < cutoff,
        "max_count": max_count,
        "threshold": cutoff,
        "window_size": n
    }

def calculate_shannon_entropy(bits):
    """
    Shannon Entropy of the bitstream.
    Ideal entropy for a truly random bitstream is 1.0 bit per bit.
    """
    n = len(bits)
    if n == 0:
        return {"entropy": 0.0, "pass": False}
        
    ones = bits.count('1')
    zeros = n - ones
    p1 = ones / n
    p0 = zeros / n
    
    entropy = 0.0
    if p0 > 0:
        entropy -= p0 * math.log2(p0)
    if p1 > 0:
        entropy -= p1 * math.log2(p1)
        
    return {
        "entropy": entropy,
        "pass": entropy >= 0.95
    }

def calculate_chi_square(bits):
    """
    Chi-Square statistic and p-value on bit counts.
    With 1 degree of freedom, p-value = erfc(|ones - zeros| / sqrt(2 * n)).
    A p-value >= 0.01 indicates statistical uniformity.
    """
    n = len(bits)
    if n == 0:
        return {"chi_sq": 0.0, "p_value": 0.0, "pass": False}
        
    ones = bits.count('1')
    zeros = n - ones
    chi_sq = ((ones - zeros) ** 2) / n
    p_value = math.erfc(abs(ones - zeros) / math.sqrt(2.0 * n))
    
    return {
        "chi_sq": chi_sq,
        "p_value": p_value,
        "pass": p_value >= 0.01
    }

def calculate_hamming_weight(bits):
    """
    Hamming Weight (density of 1-bits).
    Ideal is 0.5.
    """
    n = len(bits)
    if n == 0:
        return {"ones": 0, "zeros": 0, "ratio": 0.0, "pass": False}
        
    ones = bits.count('1')
    zeros = n - ones
    ratio = ones / n
    
    return {
        "ones": ones,
        "zeros": zeros,
        "ratio": ratio,
        "pass": 0.40 <= ratio <= 0.60
    }

def calculate_serial_correlation(bits):
    """
    Serial Correlation Coefficient at lag 1.
    Measures linear dependency between adjacent bits.
    Should be close to 0.0 (pass threshold is +/- 0.2).
    """
    n = len(bits)
    if n < 2:
        return {"correlation": 0.0, "pass": False}
        
    x = [int(b) for b in bits]
    mean = sum(x) / n
    
    num = sum((x[i] - mean) * (x[i+1] - mean) for i in range(n - 1))
    denom = sum((x[i] - mean) ** 2 for i in range(n))
    
    if denom == 0:
        correlation = 1.0
    else:
        correlation = num / denom
        
    return {
        "correlation": correlation,
        "pass": abs(correlation) <= 0.2
    }

def calculate_monte_carlo_pi(bits):
    """
    Monte Carlo Pi estimation using pairs of bytes in the key.
    Constructs coordinates in [0, 1] x [0, 1] and calculates inside/outside ratio.
    Returns the points list for rendering as an interactive canvas/SVG scatter plot.
    """
    n = len(bits)
    if n < 16:
        return {"pi_estimate": 0.0, "error_percent": 100.0, "points": [], "pass": False}
        
    # Group bits into 8-bit bytes
    bytes_list = []
    for i in range(0, n - 7, 8):
        byte_str = bits[i:i+8]
        bytes_list.append(int(byte_str, 2))
        
    points = []
    inside_count = 0
    
    # Form coordinates from pairs of consecutive bytes
    for i in range(0, len(bytes_list) - 1, 2):
        bx = bytes_list[i]
        by = bytes_list[i+1]
        px = bx / 255.0
        py = by / 255.0
        inside = (px*px + py*py) <= 1.0
        if inside:
            inside_count += 1
        points.append({"x": px, "y": py, "inside": inside})
        
    total_points = len(points)
    if total_points == 0:
        return {"pi_estimate": 0.0, "error_percent": 100.0, "points": [], "pass": False}
        
    pi_estimate = 4.0 * inside_count / total_points
    error_percent = abs(pi_estimate - math.pi) / math.pi * 100.0
    
    return {
        "pi_estimate": pi_estimate,
        "error_percent": error_percent,
        "points": points,
        "inside_count": inside_count,
        "total_points": total_points,
        "pass": True
    }

def run_production_tests(bits):
    """
    Runs the entire production testing suite on the unexpanded key.
    """
    return {
        "rct": repetition_count_test(bits),
        "apt": adaptive_proportion_test(bits),
        "entropy": calculate_shannon_entropy(bits),
        "chi_square": calculate_chi_square(bits),
        "hamming": calculate_hamming_weight(bits),
        "correlation": calculate_serial_correlation(bits),
        "monte_carlo": calculate_monte_carlo_pi(bits)
    }

if __name__ == "__main__":
    # Self-test code
    import sys
    test_key = "11010110010110100101011001101001" * 8 # 256 bits
    print("Running self-test on 256-bit test key...")
    res = run_production_tests(test_key)
    print(f"Repetition Count Test: {res['rct']}")
    print(f"Adaptive Proportion Test: {res['apt']}")
    print(f"Shannon Entropy: {res['entropy']}")
    print(f"Chi-Square: {res['chi_square']}")
    print(f"Hamming Weight: {res['hamming']}")
    print(f"Serial Correlation: {res['correlation']}")
    print(f"Monte Carlo Pi: Estimate={res['monte_carlo']['pi_estimate']:.4f}, Points Count={res['monte_carlo']['total_points']}")
