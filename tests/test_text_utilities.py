#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_text_utilities.py

Unit tests for text_utilities.py.
"""

import unittest

from src.text_utilities import chunk_text, chunk_markdown, extract_md_frontmatter


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def _valid_frontmatter_md(
    title: str = "Test Page",
    page_id: str = "1",
    source: str = "http://example.com",
    revision_id: str = "1",
    body: str = "# Hello World\n\nSome content.",
) -> str:
    """Build a markdown document with valid frontmatter for tests."""
    return f"""---
title: {title}
page_id: {page_id}
source: {source}
revision_id: {revision_id}
---

{body}
"""


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestChunkText(unittest.TestCase):
    """Tests for character-based text chunking."""

    def test_empty_text_returns_empty_list(self):
        """Empty input should produce no chunks."""
        self.assertEqual(chunk_text(""), [])

    def test_short_text_returns_single_chunk(self):
        """Text shorter than max_chars should stay in one chunk."""
        text = "Short wiki paragraph."
        chunks = chunk_text(text, max_chars=1500, overlap=200)

        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0], text)

    def test_long_text_produces_multiple_chunks(self):
        """Long text should be split into multiple chunks."""
        text = "word " * 400
        chunks = chunk_text(text, max_chars=1500, overlap=200)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 1500 for chunk in chunks))

    def test_overlap_is_applied_between_chunks(self):
        """Consecutive chunks should share overlapping characters."""
        text = "a" * 40+ "b"*40 + "c"*20
        chunks = chunk_text(text, max_chars=40, overlap=10)

        self.assertEqual(len(chunks), 3)
        self.assertEqual(chunks[0], "a" * 40)
        self.assertEqual(chunks[1], "a" * 10 + "b" * 30)
        self.assertEqual(chunks[2], "b" * 20 + "c" * 20)

    def test_whitespace_only_tail_is_skipped(self):
        """Whitespace-only chunks at boundaries should not be returned."""
        text = "content" + (" " * 50)
        chunks = chunk_text(text, max_chars=10, overlap=2)

        self.assertTrue(all(chunk.strip() for chunk in chunks))


class TestChunkMarkdown(unittest.TestCase):
    """Tests for heading-aware markdown chunking."""

    def test_plain_text_without_headings(self):
        """Markdown without headings should still produce chunks."""
        text = "Plain paragraph without headings."
        chunks = chunk_markdown(text)

        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0], text)

    def test_small_sections_are_merged(self):
        """Neighboring sections below min_chars should be merged."""
        text = "# Section One\nShort text.\n\n# Section Two\nAlso short."
        chunks = chunk_markdown(text, max_chars=1500, overlap=200, min_chars=700)

        self.assertEqual(len(chunks), 1)
        self.assertIn("Section One", chunks[0])
        self.assertIn("Section Two", chunks[0])

    def test_large_sections_stay_separate(self):
        """Sections large enough should remain separate chunks."""
        section_a = "# Section A\n" + ("alpha " * 200)
        section_b = "# Section B\n" + ("beta " * 200)
        text = section_a + "\n\n" + section_b

        chunks = chunk_markdown(text, max_chars=1500, overlap=200, min_chars=700)

        self.assertEqual(len(chunks), 2)
        self.assertTrue(chunks[0].startswith("# Section A"))
        self.assertTrue(chunks[1].startswith("# Section B"))

    def test_oversized_section_is_split_with_overlap(self):
        """A single oversized section should be split into overlapping chunks."""
        long_body = "sentence " * 300
        text = f"# Big Section\n{long_body}"

        chunks = chunk_markdown(text, max_chars=1500, overlap=200, min_chars=700)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 1500 for chunk in chunks))

    def test_tiny_final_chunk_is_merged_backward(self):
        """A final chunk smaller than min_chars should merge into the previous one."""
        large_section = "# Main\n" + ("blah " * 100)
        tiny_section = "# Tiny\nEnd."
        text = large_section + "\n\n" + tiny_section

        chunks = chunk_markdown(text, max_chars=1500, overlap=200, min_chars=700)

        self.assertEqual(len(chunks), 1)
        self.assertIn("# Tiny", chunks[0])
        self.assertIn("End.", chunks[0])


class TestExtractMdFrontmatter(unittest.TestCase):
    """Tests for markdown frontmatter extraction."""

    def test_valid_frontmatter_is_parsed(self):
        """Valid frontmatter should return metadata and stripped body content."""
        text = _valid_frontmatter_md()
        metadata, content = extract_md_frontmatter(text)

        self.assertEqual(metadata["title"], "Test Page")
        self.assertEqual(metadata["page_id"], "1")
        self.assertEqual(metadata["source"], "http://example.com")
        self.assertEqual(metadata["revision_id"], "1")
        self.assertEqual(content, "# Hello World\n\nSome content.")

    def test_value_with_colon_is_preserved(self):
        """Values containing colons should be parsed correctly."""
        text = _valid_frontmatter_md(source="http://example.com:8080/wiki")
        metadata, _ = extract_md_frontmatter(text)

        self.assertEqual(metadata["source"], "http://example.com:8080/wiki")

    def test_missing_opening_delimiter_raises(self):
        """Files without leading '---' should raise ValueError."""
        text = "title: Test\n\n# Body"

        with self.assertRaises(ValueError) as ctx:
            extract_md_frontmatter(text)

        self.assertIn("Missing frontmatter", str(ctx.exception))

    def test_missing_closing_delimiter_raises(self):
        """Frontmatter without closing '---' should raise ValueError."""
        text = "---\ntitle: Test\npage_id: 1\nsource: http://example.com\n\n# Body"

        with self.assertRaises(ValueError) as ctx:
            extract_md_frontmatter(text)

        self.assertIn("Malformed frontmatter", str(ctx.exception))

    def test_missing_required_field_raises(self):
        """Missing required metadata fields should raise ValueError."""
        text = """---
title: Test Page
source: http://example.com
---

# Body
"""

        with self.assertRaises(ValueError) as ctx:
            extract_md_frontmatter(text)

        self.assertIn("page_id", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
