#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
config_project.py

Configuration settings for the internal MediaWiki → embeddings → LLM workflow.

This module centralizes non-secret, project instance specific configuration values
such as:
- MediaWiki API endpoint
"""
from src.config.secrets.secrets_loader import get_llm_config

#------------------------------------------
# WIKI CONFIGURATION (Both Projects)
#------------------------------------------
PAGE_MODE = "custom" # "custom" or "all"
# List of media wiki pages to download (use if PAGE_MODE is "custom")
PAGE_TITLES = [
    "Example1",
    "Example2",
    "Example3",
]

#------------------------------------------
# LOCAL LLM
#------------------------------------------
# Prepared model selection (feel free to add your own)
LLM_MODEL_GEMMA2 = 'gemma2:2b'
LLM_MODEL_GEMMA3 = 'gemma3:4b'
LLM_MODEL_GEMMA4 = 'gemma4:12b'
LLM_MODEL_QWEN3 = 'qwen3:4b-instruct'
LLM_MODEL_PHI4 = 'phi4-mini'
# Model in use
LOCAL_LLM_MODEL = LLM_MODEL_GEMMA2

#------------------------------------------
# LOCAL RETRIEVAL
#------------------------------------------
# Prepared model selection (feel free to add your own)
MODEL_SMALL_MULTILINGUAL = "intfloat/multilingual-e5-small" # ~470 MB
#MODEL_MEDIUM_MULTILINGUAL = "intfloat/multilingual-e5-base" # ~1060 MB
# Model in use
RETRIEVAL_DEFAULT_MODEL = MODEL_SMALL_MULTILINGUAL

#------------------------------------------
# OPEN WEBUI
#------------------------------------------
LLM_KNOWLEDGE_BASE_NAME = "MediaWiki"

#------------------------------------------
# SECRETS (Both Projects)
#------------------------------------------
# Do not change this section! 
# To change the secrets, you need to edit your secrets_plain.yaml file.
try:
    LLM_API_BASE, LLM_API_KEY, WIKI_API_URL, WIKI_BASE_URL = get_llm_config()
except Exception as e:
    print(f"WARNING: Failed to load LLM config in config_project.py: {e}.")
    LLM_API_BASE, LLM_API_KEY, WIKI_API_URL, WIKI_BASE_URL = "", "", "", ""
    # Fail loudly so you see the *real* error when importing this module
    # raise RuntimeError(f"Failed to load LLM config in config_project.py: {e}") from e #TODO: add back in error.