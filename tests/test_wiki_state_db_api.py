#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_wiki_state_db_api.py

Unittests.
"""

import unittest
import os
import time

from src.wiki_state_db_api import WikiStateRepo

# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestWikiStateRepo(unittest.TestCase):
    """Basic tests for similarity search over wiki embeddings."""

    def setUp(self):
        """Runs before each test."""
        self.test_db = "test_wiki.db"

        if os.path.exists(self.test_db):
            os.remove(self.test_db)

        self.repo = WikiStateRepo(self.test_db)

        self.page_id = "12345"
        self.revision_id_v1 = "rev1"
        self.revision_id_v2 = "rev2"

    def tearDown(self):
        self.repo.close()

        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    # ---------------------------------------------------------
    # 1. Ensure + up-to-date + download flow
    # ---------------------------------------------------------
    def test_page_lifecycle_download_state(self):

        # no record yet
        self.assertFalse(
            self.repo.is_up_to_date(self.page_id, self.revision_id_v1)
        )

        # ensure record exists
        self.repo.ensure_page_record(self.page_id, self.revision_id_v1)

        # now revision matches
        self.assertTrue(
            self.repo.is_up_to_date(self.page_id, self.revision_id_v1)
        )

        # mark download
        self.repo.mark_downloaded(self.page_id, self.revision_id_v1)

        # still up to date
        self.assertTrue(
            self.repo.is_up_to_date(self.page_id, self.revision_id_v1)
        )

        # revision change should invalidate
        self.assertFalse(
            self.repo.is_up_to_date(self.page_id, self.revision_id_v2)
        )

    # ---------------------------------------------------------
    # 2. Upload needed logic
    # ---------------------------------------------------------
    def test_upload_needed_flow(self):

        self.repo.ensure_page_record(self.page_id, self.revision_id_v1)

        # not embedded yet → upload needed
        self.assertTrue(self.repo.upload_needed(self.page_id))

        # mark as embedded
        self.repo.mark_embedded(self.page_id, "file_abc")

        # now upload should no longer be needed
        self.assertFalse(self.repo.upload_needed(self.page_id))

    # ---------------------------------------------------------
    # 3. OpenWebUI file ID storage
    # ---------------------------------------------------------
    def test_openwebui_file_id_storage(self):

        self.repo.ensure_page_record(self.page_id, self.revision_id_v1)

        self.assertIsNone(self.repo.get_openwebui_file_id(self.page_id))

        self.repo.set_openwebui_file_id(self.page_id, "file_123")

        self.assertEqual(
            self.repo.get_openwebui_file_id(self.page_id),
            "file_123"
        )

    # ---------------------------------------------------------
    # 4. mark_seen + stale cleanup
    # ---------------------------------------------------------
    def test_stale_page_removal(self):

        self.repo.ensure_page_record(self.page_id, self.revision_id_v1)
        self.repo.mark_seen(self.page_id)

        # should exist
        row = self.repo.conn.execute(
            "UPDATE wiki_pages SET last_seen = 0 WHERE page_id=?",
            (self.page_id,)
        )
        self.repo.conn.commit()
        self.assertIsNotNone(row)

        # artificially make it stale by inserting old timestamp
        self.repo.conn.execute(
            "UPDATE wiki_pages SET last_seen = 0 WHERE page_id=?",
            (self.page_id,)
        )
        self.repo.conn.commit()

        self.repo.remove_stale_pages(max_age_days=1)

        # now record should be gone
        row = self.repo.conn.execute(
            "SELECT page_id FROM wiki_pages WHERE page_id=?",
            (self.page_id,)
        ).fetchone()

        self.assertIsNone(row)


if __name__ == "__main__":
    unittest.main()