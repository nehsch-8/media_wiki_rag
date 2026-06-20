#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
text_utilities.py

Utility functions for working with wiki text:
- Chunking long texts into smaller pieces for embedding.
"""

from __future__ import annotations
from typing import List
import re


def chunk_text(text: str, max_chars: int = 1500, overlap: int = 200) -> List[str]:
    """
    Split text into overlapping character-based chunks.

    Args:
        text: The full text to split.
        max_chars: Maximum number of characters per chunk.
        overlap: Number of characters of overlap between consecutive chunks.

    Returns:
        List of text chunks.
    """
    chunks: List[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + max_chars, text_len)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == text_len:
            break
        start = end - overlap
        if start < 0:
            start = 0
            
    return chunks

import re
from typing import List


def chunk_markdown(
    text: str,
    max_chars: int = 1500,
    overlap: int = 200,
    min_chars: int = 700,
) -> List[str]:
    """
    Split markdown into heading-aware chunks.

    Rules:
    - Prefer heading boundaries.
    - Merge neighboring sections if they would be too small.
    - Only split inside a section when it exceeds max_chars.
    - Allow the final chunk to be smaller than min_chars.
    """

    # Split on markdown headings
    sections = [
        s.strip()
        for s in re.split(
            r'(?=^#{1,6}\s)',
            text,
            flags=re.MULTILINE,
        )
        if s.strip()
    ]

    # Merge small neighboring sections
    merged = []
    buffer = ""

    for section in sections:
        if not buffer:
            buffer = section
            continue

        # If current accumulated chunk is still too small,
        # keep adding sections to it.
        if len(buffer) < min_chars:
            buffer += "\n\n" + section
        else:
            merged.append(buffer)
            buffer = section

    if buffer:
        merged.append(buffer)

    # If the last chunk is tiny, merge it backward
    if (
        len(merged) > 1
        and len(merged[-1]) < min_chars
    ):
        merged[-2] += "\n\n" + merged[-1]
        merged.pop()

    # Split oversized merged sections
    chunks = []

    for section in merged:
        if len(section) <= max_chars:
            chunks.append(section)
            continue

        start = 0
        while start < len(section):
            end = min(start + max_chars, len(section))

            chunk = section[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end == len(section):
                break

            start = end - overlap

    return chunks

def extract_md_frontmatter(text: str) -> tuple[dict, str]:
    """
    Extract YAML-like frontmatter from markdown.

    Raises:
        ValueError if frontmatter is missing or malformed.
    """

    if not text.startswith("---"):
        raise ValueError("Missing frontmatter: file does not start with '---'")

    parts = text.split("---", 2)

    if len(parts) < 3:
        raise ValueError("Malformed frontmatter: missing closing '---'")

    _, frontmatter, content = parts

    metadata = {}

    lines = frontmatter.strip().split("\n")

    for line in lines:
        line = line.strip()

        if not line or ":" not in line:
            continue

        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip()

    # Optional: enforce minimum required fields
    required_fields = ["title", "page_id", "source"]

    missing = [f for f in required_fields if f not in metadata]

    if missing:
        raise ValueError(f"Missing required frontmatter fields: {missing}")

    return metadata, content.strip()