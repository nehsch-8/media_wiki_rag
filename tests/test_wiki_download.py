import unittest
import shutil
from pathlib import Path

# own, local imports
from src.wiki_download import download_wiki_pages
from src.config.config_paths import WIKI_PAGES_DIR

# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestWikiDownload(unittest.TestCase):
    """Basic tests for similarity search over wiki embeddings."""

    def test_custom_markdown_download_creates_files(self):
        """
        End-to-end test:
        - downloads custom pages as markdown
        - verifies that files are created
        """

        # ensure clean test directory
        if WIKI_PAGES_DIR.exists():
            shutil.rmtree(WIKI_PAGES_DIR)

        # run pipeline
        download_wiki_pages(mode="markdown", pages="custom")

        # check directory exists
        self.assertTrue(
            WIKI_PAGES_DIR.exists(),
            msg="Output directory was not created",
        )

        # check at least one file exists
        files = list(WIKI_PAGES_DIR.glob("*.md"))
        self.assertGreater(
            len(files),
            0,
            msg="No markdown files were created",
        )

        # sanity check: files not empty
        self.assertTrue(
            all(f.stat().st_size > 0 for f in files),
            msg="Some files are empty",
        )

        # pick one file for deeper validation
        file = next(WIKI_PAGES_DIR.glob("*.md"))
        content = file.read_text(encoding="utf-8")

        # frontmatter checks
        self.assertIn("---", content)
        self.assertIn("title:", content)
        self.assertIn("page_id:", content)

        # source URL check
        self.assertIn("source:", content)

if __name__ == "__main__":
    unittest.main()