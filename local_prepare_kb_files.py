#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
local_prepare_kb_files.py

Main skript intended for weekly updates of the WikiMedia 
Knowledge Base of the Open WebUI.
"""
import datetime

# own, local imports
from src.wiki_download import download_wiki_pages
from src.wiki_state_db_api import WikiStateRepo
from src.config.config_paths import WIKI_PAGES_DIR
from src.config.config_project import PAGE_MODE

def prepare_kb_files() -> bool:
  # LOG Update start
  print("=" * 60)
  print("STARTING KNOWLEDGE BASE UPDATE")
  print(f"Timestamp: {datetime.datetime.now().isoformat()}")
  print("=" * 60)
  
  # STEP 1 - Download the Media-Wiki pages
  # --------------------------------------
  download_wiki_pages(mode="markdown", pages=PAGE_MODE)

  # STEP 2 - Clean old stuff from data-base
  # ---------------------------------------
  DB_wiki_files_status = WikiStateRepo()
  DB_wiki_files_status.remove_stale_pages()

  return True

if __name__ == '__main__':
  prepare_kb_files()