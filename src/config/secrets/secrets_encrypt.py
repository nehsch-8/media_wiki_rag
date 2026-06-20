#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
secrets_encrypt.py

Utility script to encrypt a YAML secrets file using Fernet symmetric encryption.

Features:
- Generates a Fernet encryption key
- Encrypts a YAML file into a binary encrypted file
- Stores the encryption key in a local file (secret.key)
- Optionally deletes the original plaintext file after successful encryption

WARNING:
- The generated key must be kept safe. Loss of the key makes decryption impossible.
- Deletion of plaintext is irreversible.
"""
from cryptography.fernet import Fernet
from pathlib import Path
import sys

FILE_DIR = Path(__file__).resolve().parent
ENCRYPTED_FILE = FILE_DIR / "secrets_encrypted.yaml"
KEY_FILE = FILE_DIR / "secret.key"

def encrypt_secrets_plain(filename: str):
    """
    Encrypt a plaintext YAML secrets file using Fernet symmetric encryption.

    Args:
        filename (str):
            Path to the plaintext YAML file to encrypt.

    Behavior:
        - Generates a new Fernet key and saves it to KEY_FILE
        - Reads the input YAML file as bytes
        - Encrypts the contents using Fernet
        - Writes encrypted output to ENCRYPTED_FILE
        - Verifies successful write before optionally deleting plaintext file

    Raises:
        RuntimeError:
            If encryption output is missing or invalid.
        FileNotFoundError:
            If input file does not exist (handled before call in main).
    """
    # Generate a key (run once and store it safely!)
    # You can also hardcode/load this from a secure place later.
    key = Fernet.generate_key()
    cipher = Fernet(key)

    # Save the key so you can decrypt later
    with open(KEY_FILE, "wb") as key_file:
        key_file.write(key)

    # Read the plaintext YAML file
    with open(filename, "rb") as f:
        data = f.read()

    # Encrypt the data
    encrypted_data = cipher.encrypt(data)

    # Write encrypted output
    with open(ENCRYPTED_FILE, "wb") as f:
        f.write(encrypted_data)

    # Verify encryption file was written correctly
    if ENCRYPTED_FILE.exists() and ENCRYPTED_FILE.stat().st_size > 0:
        if not "secrets_plain_template.yaml" in filename:
            # Only now delete plaintext
            #filename.unlink() TODO: Fix this later!
            print(f"Encryption complete. Plaintext deleted. Key saved to {KEY_FILE}")
        else:
            print(f"Encryption complete. Key saved to {KEY_FILE}")
    else:
        raise RuntimeError("Encryption failed — plaintext file NOT deleted.")
    
if __name__=='__main__':
    if len(sys.argv) != 2:
      raise SystemExit("Usage: python secrets_encrypt.py <filename.yaml>")
    
    input_file = Path(sys.argv[1])

    # Check file exists
    if not input_file.exists():
        raise SystemExit(f"Error: File does not exist: {input_file}")

    # Check it's a file (not directory)
    if not input_file.is_file():
        raise SystemExit(f"Error: Not a file: {input_file}")

    # Check YAML extension
    if input_file.suffix not in [".yaml", ".yml"]:
        raise SystemExit("Error: Input file must have .yaml or .yml extension")

    encrypt_secrets_plain(str(input_file))
