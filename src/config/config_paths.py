#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
config_paths.py

Configuration settings for the internal paths.
"""
#------------------------------------------
# IMPORTS
#------------------------------------------
from pathlib import Path

#------------------------------------------
# PROJECT DIRECTORIES
#------------------------------------------
# Directory where this file (config_paths.py) lives
SRC_DIR = Path(__file__).resolve().parent
# Base project directory
BASE_DIR = SRC_DIR.parent.parent
#print(f"BASE_DIR = {BASE_DIR}")
# A "data" subdirectory inside the project
DATA_DIR = BASE_DIR / "data"
#print(f"BASE_DIR = {DATA_DIR}")
# Dir for the (language) models
MODEL_DIR = BASE_DIR / "models"

#------------------------------------------
# DATA FILES and DIRS
#------------------------------------------
# markdown wiki data dir
WIKI_PAGES_DIR = DATA_DIR / "wiki_context"

