#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wiki_download.py

Downloads Wiki Contents to data/ directory
"""

import requests
import json
from pathlib import Path
import re
import pypandoc
from itertools import islice

# own local imports
from src.config.config_project import WIKI_API_URL, PAGE_MODE, PAGE_TITLES, WIKI_BASE_URL
from src.config.config_paths import WIKI_PAGES_FILE_JSON, WIKI_PAGES_DIR
from src.wiki_state_db_api import WikiStateRepo

# ------------------------------------------
# HELPERS
# ------------------------------------------
def sanitize_filename(name: str) -> str:
    """
    Convert page title into filesystem-safe filename.
    """
    name = re.sub(r"[^a-zA-Z0-9_-]+", "_", name)
    name = re.sub(r"_+", "_", name)
    return name

def chunked(iterable, size=100):
    """
    Splits an iterable into fixed-size chunks.

    Args:
        iterable (Iterable): Input iterable to be chunked.
        size (int): Maximum size of each chunk.

    Yields:
        list:
            A list of items of length up to `size`.
    """
    it = iter(iterable)
    while chunk := list(islice(it, size)):
        yield chunk

# ------------------------------------------
# PRODUCE MEDIAWIKI PAGE DOWNLOADS PIPELINE
# ------------------------------------------
# Generate list of all filenames
def iter_all_pages(namespace=0, limit=500):
    """
    Stream all page titles from a MediaWiki.

    This generator iterates over the MediaWiki `allpages` API endpoint,
    automatically handling pagination via the `apcontinue` parameter.

    Args:
        namespace (int, optional): MediaWiki namespace to query.

        limit (int, optional): Number of pages to fetch per request (batch size).

    Yields:
        dict:
            A page descriptor:
                - pageid (int): Unique MediaWiki page ID
                - title (str): Page title
    """
    # preparre allpages request parameters
    params = {
        "action": "query",
        "format": "json",
        "list": "allpages",
        "apnamespace": namespace,
        "aplimit": limit,
    }

    # connect to mediawiki
    session = requests.Session()
    while True:
        # get the first <limit> page titles
        resp = session.get(WIKI_API_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
        pages = data.get("query", {}).get("allpages", [])
        for page in pages:
            yield {
                "pageid": page["pageid"],
                "title": page["title"],
            }

        # pagination control --> repeat sending the request if not yet all pages.
        if "continue" not in data:
            break # stops if all titles received
        # repeat sending updated request if not yet all pages.
        params["apcontinue"] = data["continue"]["apcontinue"]


# generate the titles of all pages to download
def iter_page_titles(source_mode: str):
    """
    Selects the source of pages to process.

    Args:
        source_mode (str):
            - "all"     → iterate all wiki pages
            - "custom"  → use PAGE_TITLES list

    Yields:
        str:
            Page title
    """

    valid_modes = {"all", "custom"}
    if source_mode not in valid_modes:
        raise ValueError(
            f"Invalid source_mode: {source_mode}. Must be one of {sorted(valid_modes)}"
        )

    # ALL PAGES
    if source_mode == "all":
        for page in iter_all_pages():
            yield page["title"]

    # CUSTOM LIST
    elif source_mode == "custom":
        yield from PAGE_TITLES


# generate download of given pages
def iter_pages(titles_generator, chunk_size=50):
    """
    Streams a given list of pages from a MediaWiki.

    This generator iterates over the MediaWiki `allpages` API endpoint,
    automatically handling pagination via the `apcontinue` parameter.

    Args:
        titles (Iterable[str]): Iterable of MediaWiki page titles to fetch

    Yields:
        dict:
            Normalized page object:
                - page_id (str)
                - title (str)
                - content (str)
    """
    # Get junks of titles iterator
    for titles in chunked(titles_generator, chunk_size):

      # prepare query for pages
      params = {
          "action": "query",
          "format": "json",
          "prop": "info|revisions",
          "rvprop": "ids|timestamp|content",
          "rvslots": "main",
          "titles": "|".join(titles),
      }

      resp = requests.get(WIKI_API_URL, params=params)
      resp.raise_for_status()
      data = resp.json()

      pages = data.get("query", {}).get("pages", {})

      for _, page in pages.items():

          revisions = page.get("revisions", [])
          if not revisions:
              continue

          slots = revisions[0].get("slots", {})
          content = slots.get("main", {}).get("*", "")

          yield {
              "page_id": str(page.get("pageid")),
              "title": page.get("title"),
              "revision_id": revisions[0].get("revid"),
              "timestamp": revisions[0].get("timestamp"),
              "content": content,
          }

# ------------------------------------------
# JSON DOWNLOAD
# ------------------------------------------
def save_pages_as_json(titles_generator):
    """
    Streams wiki pages and writes them as a JSON array to disk.

    Args:
        titles_generator (Iterable[str]):
            Stream of page titles.
    """
    # open the output file
    with WIKI_PAGES_FILE_JSON.open("w", encoding="utf-8") as f:
        # starting bracket for pages list
        f.write("[\n")
        first = True

        # iterate over all pages
        for page in iter_pages(titles_generator):
            # add a list entry end comma and a linebreak if appending file
            if not first:
                f.write(",\n")
            # add file content
            json.dump(page, f, ensure_ascii=False)
            first = False
            print(f"Processing {page['title']}...")

        # closing bracket for pages list
        f.write("\n]\n")

    print(f"Saved streaming JSON to {WIKI_PAGES_FILE_JSON}")

# ------------------------------------------
# MARKDOWN EXPORT
# ------------------------------------------
def save_pages_as_markdown(titles_generator, cleanup: bool=True):
    """
    Convert MediaWiki pages to markdown and save them as .md files.

    Each page is saved as an individual .md file containing:g
        - YAML frontmatter (title, page_id, source URL)
        - Markdown-converted content

    Each markdown file contains frontmatter metadata:
        - title
        - page_id
        - source URL
    """
    # assure output dir exists
    WIKI_PAGES_DIR.mkdir(parents=True, exist_ok=True)

    # Init DB
    DB_wiki_files_status = WikiStateRepo()

    # iterate over all pages
    for page in iter_pages(titles_generator):
        # extract markdown contents
        title = page["title"]
        page_id = page["page_id"]
        rev_id = page["revision_id"]
        rev_time = page["timestamp"]
        content = page["content"]
        source_url = f"{WIKI_BASE_URL}/{title.replace(' ', '_')}"

        # determine filename
        filename = sanitize_filename(title) + ".md"
        filepath = WIKI_PAGES_DIR / filename

        # check in DB if file requires downloading
        if filepath.exists() and DB_wiki_files_status.is_up_to_date(page_id, rev_id):
            print(f"Skipping {title} download (already up-to-date)")
            continue

        # convert page content from mediawiki to markdown style
        markdown_content = pypandoc.convert_text(
            content,
            to="md",
            format="mediawiki"
        )

        # some optional cleanup
        if cleanup:
            # Remove separator lines
            markdown_content = re.sub(r'(?m)^[\s_\-=*]{20,}$', '', markdown_content)
            markdown_content = re.sub(r'\\([_\-*`])', r'\1', markdown_content)
            markdown_content = re.sub(r'(?m)^\s*[-_=*]{5,}\s*$', '', markdown_content)
            markdown_content = re.sub(r'_{7,}', '', markdown_content)
            # Get rid of excessive newlines
            markdown_content = re.sub(r'\n{3,}', '\n\n', markdown_content)
            # Remove some Media Wiki Stuff
            markdown_content = re.sub(r'\[\[File:.*?\]\]', '', markdown_content, flags=re.I)
            markdown_content = re.sub(r'(?im)^#redirect.*$', '', markdown_content)
            # Trim whitespaces at the ends
            markdown_content = markdown_content.strip()
            # Normalize multi-spaces and tabs to just one single space
            markdown_content = re.sub(r'[ \t]+', ' ', markdown_content)

        # build markdown file
        markdown = f"""---
title: {json.dumps(title, ensure_ascii=False)}
page_id: {page_id}
source: {source_url}
revision_id: {rev_id}
revision_timestamp: {rev_time}
---

# {title}

{markdown_content}
"""
        
        # save file
        filepath.write_text(markdown, encoding="utf-8")

        # Update page DB entry 
        DB_wiki_files_status.mark_downloaded(page_id, rev_id)

        # final Success information
        print(f"Saved {filepath}")

# ------------------------------------------
# MAIN DOWNLOAD PIPELINE
# ------------------------------------------
def download_wiki_pages(mode: str="markdown", pages: str="custom"):
    """
    Entry point for downloading MediaWiki pages.

    Args:
        mode (str):
            Output format:
            - "json": single JSON file
            - "markdown": per-page markdown files

        pages (str):
            Page source:
            - "custom": predefined PAGE_TITLES list
            - "all": full wiki crawl via API
    """
    print(f"Downloading wiki pages in {mode} mode with pages: {pages}")
    # check validity of arguments
    valid_modes = {"json", "markdown"}
    if mode not in valid_modes:
        raise ValueError(f"Invalid mode: {mode}. Must be one of {sorted(valid_modes)}")
    
    valid_pages = {"all", "custom"}
    if pages not in valid_pages:
        raise ValueError(f"Invalid pages: {pages}. Must be one of {sorted(valid_pages)}")
    
    # get unified title stream
    title_generator = iter_page_titles(pages)

    # MARKDOWN MODE
    if mode == "markdown":
        save_pages_as_markdown(title_generator)
    
    # JSON MODE
    elif mode == "json":
        save_pages_as_json(title_generator)

#------------------------------------------
# RUN
#------------------------------------------
if __name__ == "__main__":
    download_wiki_pages(mode="markdown", pages=PAGE_MODE)