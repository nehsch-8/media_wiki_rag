#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
secrets_loader.py
Load secrets from a Fernet-encrypted YAML file.

- Reads encryption key from secret.key
- Decrypts secrets_encrypted.yaml in memory
- Never writes plaintext secrets to disk
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Tuple

import yaml
from cryptography.fernet import Fernet

FILE_DIR = Path(__file__).resolve().parent
SECRETS_FILE = FILE_DIR / "secrets_encrypted.yaml"
KEY_FILE = FILE_DIR / "secret.key"


def load_secrets() -> Dict[str, Any]:
    """
    Decrypt and return secrets as a dictionary.
    """

    if not SECRETS_FILE.exists():
        raise FileNotFoundError(f"Encrypted secrets file not found: {SECRETS_FILE}")

    if not KEY_FILE.exists():
        raise FileNotFoundError(f"Encryption key not found: {KEY_FILE}")

    # Load encryption key
    key = KEY_FILE.read_bytes()
    cipher = Fernet(key)

    # Read encrypted data
    encrypted_data = SECRETS_FILE.read_bytes()

    # Decrypt
    try:
        plaintext = cipher.decrypt(encrypted_data).decode("utf-8")
    except Exception as e:
        raise RuntimeError(f"Failed to decrypt secrets: {e}")

    # Parse YAML safely
    secrets = yaml.safe_load(plaintext)

    if not isinstance(secrets, dict):
        raise ValueError("Secrets YAML must be a dictionary at the top level.")

    return secrets


def get_llm_config() -> Tuple[str, str, str]:
    """
    Convenience helper returning:
    (LLM_API_BASE, LLM_API_KEY, WIKI_API_URL, WIKI_BASE_URL)
    """
    secrets = load_secrets()

    try:
        return (
            secrets["LLM_API_BASE"],
            secrets["LLM_API_KEY"],
            secrets["WIKI_API_URL"],
            secrets["WIKI_BASE_URL"],
        )
    except KeyError as e:
        raise KeyError(f"Missing required secret key: {e}")