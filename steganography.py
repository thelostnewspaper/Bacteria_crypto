import cv2
import numpy as np

def text_to_binary(text):
    """Converts a string of text into a binary string representation."""
    return "".join(format(ord(c), '08b') for c in text)

def binary_to_text(binary_str):
    """Converts a binary string back into text characters."""
    chars = []
    for i in range(0, len(binary_str), 8):
        byte = binary_str[i:i+8]
        if len(byte) < 8:
            break
        chars.append(chr(int(byte, 2)))
    return "".join(chars)

def embed_message(cover_path, output_path, key, message):
    """
    Embeds a message into the LSB of a cover image at random positions
    determined by a key seed.
    """
    print(f"[Stego] Embedding message in cover: {cover_path}")
    # Load cover image in grayscale
    cover = cv2.imread(cover_path, cv2.IMREAD_GRAYSCALE)
    if cover is None:
        raise FileNotFoundError(f"Cover image not found at {cover_path}")
        
    h, w = cover.shape
    flat_cover = cover.flatten()
    
    # 1. Parse seed from key (use first 32 bits as integer)
    if len(key) < 32:
        raise ValueError("Key must be at least 32 bits long.")
    seed = int(key[:32], 2)
    np.random.seed(seed)
    
    # 2. Format binary payload: 32 bits length prefix + payload bits
    msg_binary = text_to_binary(message)
    len_binary = format(len(message), '032b')
    full_binary = len_binary + msg_binary
    
    total_bits = len(full_binary)
    if total_bits > len(flat_cover):
        raise ValueError(f"Message is too long ({total_bits} bits) to fit in {w}x{h} image ({len(flat_cover)} pixels).")
        
    # 3. Select unique embedding positions randomly
    positions = np.random.choice(len(flat_cover), total_bits, replace=False)
    
    # 4. Perform LSB replacement
    for idx, bit in enumerate(full_binary):
        pos = positions[idx]
        bit_val = int(bit)
        # Clear LSB and write new bit
        flat_cover[pos] = (flat_cover[pos] & 0xFE) | bit_val
        
    # Reconstruct and save stego image
    stego_image = flat_cover.reshape((h, w))
    cv2.imwrite(output_path, stego_image)
    print(f"[Stego] Stego image saved to {output_path}. Bits embedded: {total_bits}")

def extract_message(stego_path, key, max_msg_chars=500):
    """
    Extracts a message from the LSB of a stego image using the key seed.
    """
    print(f"[Stego] Extracting message from: {stego_path}")
    stego = cv2.imread(stego_path, cv2.IMREAD_GRAYSCALE)
    if stego is None:
        raise FileNotFoundError(f"Stego image not found at {stego_path}")
        
    flat_stego = stego.flatten()
    
    # 1. Parse seed from key
    seed = int(key[:32], 2)
    np.random.seed(seed)
    
    # 2. Determine all possible positions needed for max message length
    # 32 bits for length + 8 bits per character
    total_bits_needed = 32 + 8 * max_msg_chars
    if total_bits_needed > len(flat_stego):
        total_bits_needed = len(flat_stego)
        
    positions = np.random.choice(len(flat_stego), total_bits_needed, replace=False)
    
    # 3. Extract length prefix (first 32 bits)
    len_bits = []
    for i in range(32):
        pos = positions[i]
        len_bits.append(str(flat_stego[pos] & 1))
    
    len_str = "".join(len_bits)
    message_len = int(len_str, 2)
    print(f"[Stego] Detected message length: {message_len} characters ({message_len * 8} bits)")
    
    if message_len > max_msg_chars or message_len < 0:
        raise ValueError("Invalid message length extracted. Key might be incorrect or image corrupted.")
        
    # 4. Extract message payload bits
    msg_bits = []
    start_pos = 32
    end_pos = 32 + 8 * message_len
    
    for i in range(start_pos, end_pos):
        pos = positions[i]
        msg_bits.append(str(flat_stego[pos] & 1))
        
    msg_binary = "".join(msg_bits)
    message = binary_to_text(msg_binary)
    print(f"[Stego] Extraction complete.")
    return message
