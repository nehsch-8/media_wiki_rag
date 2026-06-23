#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
openWebUI_upload_context.py

1. authenticate with Open WebUI
2. find or create knowledge base
3. upload all markdown files
4. optionally delete old documents
5. trigger refresh/re-embedding

Result: 
- User can select to zuse an assistant that only generates answers from the uploaded context.
- RAG And Vector search active.
"""

from typing import Dict, Any
from pathlib import Path
import requests
import yaml
import json
import time

# own, local imports
from src.config.config_project import LLM_API_BASE, LLM_API_KEY, LLM_KNOWLEDGE_BASE_NAME
from src.wiki_state_db_api import WikiStateRepo

# ---------------------------------------------------------------------------
# HEADERS
# ---------------------------------------------------------------------------
HEADERS = {
    "Authorization": f"Bearer {LLM_API_KEY}"
}

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def extract_md_file_metadata(file_path: Path) -> dict:
    """
    Extract YAML frontmatter from markdown file.
    """
    content = file_path.read_text(encoding="utf-8")

    if not content.startswith("---"):
        raise ValueError(f"No frontmatter in {file_path}")

    _, frontmatter, _ = content.split("---", 2)

    return yaml.safe_load(frontmatter)

# ---------------------------------------------------------------------------
# FUNCTIONS
# ---------------------------------------------------------------------------
def get_knowledge_bases() -> list:
    """
    Fetch all knowledge bases.

    Returns:
        list of Open WebUI instance's KB objects
    """

    url = f"{LLM_API_BASE}/api/v1/knowledge/"

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    # depending on API version:
    # sometimes list directly
    # sometimes wrapped in {"items": [...]}
    if isinstance(data, dict) and "items" in data:
        return data["items"]

    return data

def create_knowledge_base(name: str, description: str = "") -> str:
    """
    Creates a knowledge base.

    Args:
        name: KB name

        description: KB description if creation needed

    Returns:
        knowledge_base_id

    http://{base_ip}/api/v1/knowledge/create
    """
    # CREATE NEW
    print(f"Creating KB: {name}")

    url = f"{LLM_API_BASE}/api/v1/knowledge/create"

    payload = {
        "name": name,
        "description": description,
        "access_grants": []
    }

    response = requests.post(
        url,
        headers={
            **HEADERS,
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=120
    )

    response.raise_for_status()
    data = response.json()
    kb_id = data["id"]

    print(f"Created KB: {name}")
    print(f"KB ID: {kb_id}")

    return kb_id

def find_knowledge_base(name: str) -> str:
    """
    Find a knowledge base by name.

    Args:
        name: KB name

    Returns:
        knowledge_base_id or None
    """
    # SEARCH EXISTING
    knowledge_bases = get_knowledge_bases()
    for kb in knowledge_bases:
        if kb["name"] == name:
            kb_id = kb["id"]
            print(f"Found existing KB: {name}")
            print(f"KB ID: {kb_id}")
            return kb_id
    
    print(f"KB not found: {name}")
    return None


def find_or_create_knowledge_base(name: str, description: str = "") -> str:
    """
    Find a knowledge base by name.
    Creates it if it does not exist.

    Args:
        name:
            KB name

        description:
            KB description if creation needed

    Returns:
        knowledge_base_id

    http://{base_ip}/api/v1/knowledge/create
    """
    # SEARCH EXISTING
    kb_id = find_knowledge_base(name)

    if kb_id == None:
      # CREATE NEW
      kb_id = create_knowledge_base(name, description)
      
      # GIVE ACCESS
      set_knowledge_base_access(kb_id, "public")

    return kb_id

def set_knowledge_base_access(kb_id: str, access_level: str) -> bool:
    """
    Change a Open WebUI's acces level. 

    Args: 
        kb_id: ID of Open WebUI Knowledge Base
        access_level: New access level. Can be "private" or "public"

    Returns:


    http://{base_ip}/api/v1/knowledge/{kb_id}/access/update
    """
    # check valid access level argument
    valid_modes = {"private", "public"}
    if access_level not in valid_modes:
        raise ValueError(
            f"Invalid access_level: {access_level}. Must be one of {sorted(valid_modes)}"
        )
    
    # build request URL
    api_knowledge_extension = "/api/v1/knowledge/"
    access_change_extension = "/access/update"

    url = (
        f"{LLM_API_BASE}{api_knowledge_extension}{kb_id}{access_change_extension}"
    )

    # Build request payload based on access level
    if access_level=="private":
        access_grants = []

    elif access_level=="public":
        access_grants = [
            {
                "principal_type": "user",
                "principal_id": "*",
                "permission": "read"
            }
        ]

    payload = {
        "access_grants": access_grants
    }

    # POST the request
    response = requests.post(
        url,
        headers={
            **HEADERS,
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=120
    )
    response.raise_for_status()

    # fetch the response
    granted_access = response.json()['access_grants']

    # check 
    if access_level=="private":
        grant_ok = granted_access == []
            

    elif access_level=="public":
        grant_ok = any(
            grant.get("principal_type") == access_grants[0]["principal_type"]
            and grant.get("principal_id") == access_grants[0]["principal_id"]
            and grant.get("permission") == access_grants[0]["permission"]
            for grant in granted_access
        )
        
    if not grant_ok:
        print(f"WARNING: Changing Knowledge Base {kb_id} access level to: {access_level} resulted in:\n{granted_access}")
        return False
    
    print(f"Knowledge Base {kb_id} access changed to: {access_level}")
    return True


def upload_file(file_path: Path, kb_id: str, file_meta: Dict[str, Any]) -> str:
    """
    Upload a file to Open WebUI.

      Args:
          file_path: Local path to file to upload

      Returns:
          file_id

    files/: http://{base_ip}/api/v1/files/?
    """
    api_files_extension = "/api/v1/files/"

    url_api_files =  url = f"{LLM_API_BASE}{api_files_extension}"

    metadata = {
        "knowledge_id": kb_id,
        "source": file_meta.get("source")
    }

    with file_path.open("rb") as f:
        files = {
            "file": (file_path.name, f),
            "metadata": (None, json.dumps(metadata))
        }

        response = requests.post(
            url_api_files,
            headers=HEADERS,
            files=files,
            timeout=120
        )

    response.raise_for_status()

    data = response.json()

    file_id = data["id"]

    print(f"Uploaded: {file_path.name}")

    return file_id

def delete_file(file_id: str):
    url = f"{LLM_API_BASE}/api/v1/files/{file_id}"

    resp = requests.delete(url, headers=HEADERS, timeout=120)
    resp.raise_for_status()

    print(f"Deleted old file: {file_id}")


def attach_file_to_knowledge_base(file_id: str, kb_id: str):
    """
    Attaches a uploaded file to Open WebUI Knowledgebase.

      Arguments:
          file_id: ???
          kb_id: 

      Returns:
          ???

    add: http://{base_ip}/api/v1/knowledge/93786c5b-24e3-417a-9181-ad6b83058d17/file/add 
    files?page=1: http://{base_ip}/api/v1/knowledge/93786c5b-24e3-417a-9181-ad6b83058d17/files?page=1
    """
    api_knowledge_extension = "/api/v1/knowledge/"
    api_file_add_extension = "/file/add"

    url = (
        f"{LLM_API_BASE}{api_knowledge_extension}{kb_id}{api_file_add_extension}"
    )

    payload = {
        "file_id": file_id
    }

    response = requests.post(
        url,
        headers={
            **HEADERS,
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    print(f"Attached file {file_id} to KB")


def upload_directory(dir_path):
    """
    Upload all markdown files in a directory.
    """
    # find knowledge base
    kb_id = find_or_create_knowledge_base(LLM_KNOWLEDGE_BASE_NAME)
    print(f"Using Knowledge Base: {kb_id}")

    # Open file status database
    DB_wiki_files_status = WikiStateRepo()

    # get files
    files = list(dir_path.glob("*.md"))
    print(f"Found {len(files)} markdown files")

    # Upload
    for file_path in files:
        try:
            # extract file metadata
            meta = extract_md_file_metadata(file_path)
            page_id = meta.get("page_id")
            revision_id = meta.get("revision_id")

            # skip if already upoladed/embedded
            if not DB_wiki_files_status.upload_needed(page_id):
                print(f"Skipped uploading {Path(file_path).name}: (already up-to-date)")
                continue
            
            # delete old version if exists
            old_file_id = DB_wiki_files_status.get_openwebui_file_id(page_id)
            if old_file_id:
                try:
                    delete_file(old_file_id)
                except Exception as e:
                    print(f"Warning: could not delete old file {old_file_id}: {e}")
            
            # upload file
            file_id = upload_file(file_path, kb_id, meta)
            # trigger embedding of uploaded file
            attach_file_to_knowledge_base(file_id, kb_id)

            # update database
            DB_wiki_files_status.ensure_page_record(page_id, revision_id)
            DB_wiki_files_status.mark_embedded(page_id, file_id)
            time.sleep(2)

        except Exception as e:
            print(f"ERROR: {file_path.name}")
            print(e)

# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    upload_directory()