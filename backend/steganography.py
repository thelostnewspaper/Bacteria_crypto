import sys
import numpy as np
from PIL import Image as PILImage

def text_to_binary(text): 
    return ''.join(format(ord(char), '08b') for char in text)

def binary_to_text(binary): 
    return ''.join(chr(int(binary[i:i+8], 2)) for i in range(0, len(binary), 8))

class LSBSteganography:
    @staticmethod
    def embed_message(cover_path, message, key, output_path='stego.png'):
        print(f"[Stego] Embedding message into {cover_path}...", file=sys.stderr, flush=True)
        img = PILImage.open(cover_path).convert('L')
        img_array = np.array(img)
        binary_message = text_to_binary(message)
        if len(binary_message) + 32 > img_array.size: 
            raise ValueError("Message too long for cover image")

        full_binary = format(len(binary_message), '032b') + binary_message

        # Robustness check for key type
        actual_key = key
        if isinstance(key, (tuple, list)) and len(key) > 0:
            actual_key = key[0]

        np.random.seed(int(str(actual_key)[:32], 2))

        positions = np.random.choice(img_array.size, len(full_binary), replace=False)
        flat_img = img_array.flatten()
        for i, pos in enumerate(positions):
            flat_img[pos] = (flat_img[pos] & 0xFE) | int(full_binary[i])

        stego_img_array = flat_img.reshape(img_array.shape)
        PILImage.fromarray(stego_img_array, 'L').save(output_path)
        print(f"[Stego] Stego image saved: {output_path}", file=sys.stderr, flush=True)
        return img_array, stego_img_array

    @staticmethod
    def extract_message(stego_path, key):
        print(f"[Stego] Extracting message from {stego_path}...", file=sys.stderr, flush=True)
        img = PILImage.open(stego_path).convert('L')
        img_array = np.array(img)

        # Robustness check for key type
        actual_key = key
        if isinstance(key, (tuple, list)) and len(key) > 0:
            actual_key = key[0]

        np.random.seed(int(str(actual_key)[:32], 2))

        flat_img = img_array.flatten()

        length_positions = np.random.choice(img_array.size, 32, replace=False)
        length_binary = ''.join([str(flat_img[pos] & 1) for pos in length_positions])
        message_length = int(length_binary, 2)
        if not (0 < message_length <= img_array.size - 32): 
            raise ValueError(f"Invalid message length detected: {message_length}. Key might be incorrect or image corrupted.")

        np.random.seed(int(str(actual_key)[:32], 2))

        all_positions = np.random.choice(img_array.size, 32 + message_length, replace=False)
        message_positions = all_positions[32:]
        message_binary = ''.join([str(flat_img[pos] & 1) for pos in message_positions])
        extracted_message = binary_to_text(message_binary)
        print(f"[Stego] Extracted message: '{extracted_message[:70]}...'", file=sys.stderr, flush=True)
        return extracted_message
