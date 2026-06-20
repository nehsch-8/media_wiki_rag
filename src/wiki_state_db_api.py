#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wiki_state_db_api.py

Handling of the database for keeping track of the state knowledge base data files.
"""

import sqlite3
from pathlib import Path

# own, local imports 
from src.config.config_paths import DATA_DIR

DB_PATH = DATA_DIR / "source_state.db"


class WikiStateRepo:
    def __init__(self, db_path=DB_PATH):
        """
        Initialize the WikiStateRepo and open a connection to the SQLite database.

        Args:
            db_path (str | Path): Path to the SQLite database file used to store
                wiki page ingestion and embedding state.
        """
        self.conn = sqlite3.connect(db_path)
        self._init_db()

    def _init_db(self):
        """
        Create the required database table if it does not already exist.
        The DB has the following fields:
        page_id (PRIMARY KEY), revision_id embedded
        """
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS wiki_pages (
            page_id TEXT,
            revision_id TEXT,
            embedded INTEGER DEFAULT 0,
            last_seen INTEGER,
            openwebui_file_id TEXT,
            PRIMARY KEY (page_id)
        )
        """)
        self.conn.commit()

    def is_up_to_date(self, page_id: str, revision_id: str) -> bool:
        """
        Check whether a wiki page is already stored with the same revision ID.

        A page is considered up to date if:
            - an entry for the page_id exists in the database
            - the stored revision_id matches the provided revision_id

        Args:
            page_id (str): Unique identifier of the wiki page.
            revision_id (str): Revision ID retrieved from the MediaWiki API.

        Returns:
            bool:
                True if the stored revision matches the provided revision ID,
                otherwise False.
        """
        row = self.conn.execute(
            "SELECT revision_id FROM wiki_pages WHERE page_id=?",
            (page_id,)
        ).fetchone()

        return row is not None and str(row[0]) == str(revision_id)

    def mark_downloaded(self, page_id: str, revision_id: str):
        """
        Insert or update the stored revision state of a downloaded wiki page.
        If the page does not yet exist in the database, a new entry is created.
        If the page already exists, its revision_id is updated to the newest value.
        The page is marked as not yet embedded (`embedded = 0`).

        Args:
            page_id (str): Unique identifier of the wiki page.
            revision_id (str): Revision ID of the downloaded page version.
        """
        self.conn.execute("""
        INSERT INTO wiki_pages(page_id, revision_id, embedded)
        VALUES (?, ?, 0)
        ON CONFLICT(page_id)
        DO UPDATE SET revision_id=excluded.revision_id, embedded = 0
        """, (page_id, revision_id))
        self.conn.commit()
        self.mark_seen(page_id)

    def mark_embedded(self, page_id: str, openwebui_file_id:str):
        """
        Mark a wiki page as successfully embedded.

        Args:
            page_id (str): Unique identifier of the wiki page.
        """
        self.conn.execute("""
        UPDATE wiki_pages SET embedded=1, openwebui_file_id = ? WHERE page_id=?
        """, (openwebui_file_id, page_id,))
        self.conn.commit()

    def upload_needed(self, page_id: str) -> bool:
        """
        Returns True if file exists but is not yet embedded.
        """
        row = self.conn.execute(
            "SELECT embedded FROM wiki_pages WHERE page_id=?",
            (page_id,)
        ).fetchone()

        # missing record OR not embedded
        return row is None or row[0] != 1

    def set_openwebui_file_id(self, page_id: str, file_id: str):
        self.conn.execute("""
            UPDATE wiki_pages
            SET openwebui_file_id = ?
            WHERE page_id = ?
        """, (file_id, page_id))
        self.conn.commit()

    def get_openwebui_file_id(self, page_id: str):
        row = self.conn.execute(
            "SELECT openwebui_file_id FROM wiki_pages WHERE page_id=?",
            (page_id,)
        ).fetchone()

        return row[0] if row else None
    
    def ensure_page_record(self, page_id: str, revision_id: str):
        """
        Ensures a DB entry exists for a page.

        If the page is not in the DB:
        - create it with embedded = 0 and store revision_id
        If it already exists:
        - do nothing (existing state is preserved)
        """
        self.conn.execute("""
        INSERT OR IGNORE INTO wiki_pages(page_id, revision_id, embedded)
        VALUES (?, ?, 0)
        """, (page_id, revision_id))

        self.conn.commit()

    def mark_seen(self, page_id: str):
        """
        Update the `last_seen` timestamp for a wiki page.

        This is useful for synchronization and cleanup workflows,
        allowing stale pages to be detected if they have not appeared
        in recent ingestion runs.

        Args:
            page_id (str): Unique identifier of the wiki page.
        """
        self.conn.execute("""
        UPDATE wiki_pages
        SET last_seen = strftime('%s','now')
        WHERE page_id = ?
        """, (page_id,))
        self.conn.commit()

    def remove_stale_pages(self, max_age_days: int = 30):
        """
        Remove database entries for pages that have not been seen recently.

        Args:
            max_age_days (int):
                Maximum allowed age in days since the page was last seen.
        """
        self.conn.execute("""
        DELETE FROM wiki_pages
        WHERE last_seen IS NOT NULL
          AND last_seen < strftime('%s','now') - (? * 86400)
        """, (max_age_days,))

        self.conn.commit()

    def close(self):
        """
        Close the SQLite database connection cleanly.
        """
        if self.conn:
            self.conn.close()