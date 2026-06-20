#!/bin/bash

# How to implement weekly:
#--------------------------------------------------------
#
# Make script executable:
#   chmod +x run_knowledge_base_update.sh
#
# Setup systemd timer:
# Service File:
#   sudo nano /etc/systemd/system/kb_update.service
#
#   [Unit]
#   Description=Weekly Knowledge Base Update
#
#   [Service]
#   Type=oneshot
#   WorkingDirectory=/path/to/project
#   ExecStart=/path/to/project/run_kb_update.sh
#
# Timer File:
#   sudo nano /etc/systemd/system/kb_update.timer
#
#   [Unit]
#   Description=Run KB update weekly
# 
#   [Timer]
#   OnCalendar=weekly
#   Persistent=true
#
#   [Install]
#   WantedBy=timers.target
# 
# Enable the service:
#   sudo systemctl daemon-reload
#   sudo systemctl enable --now kb_update.timer
#
# Check Status:
#   systemctl list-timers | grep kb_update
#
#--------------------------------------------------------

# Go to project root (two levels up from script location)
cd "$(dirname "$0")/../.."

# Activate virtual environment
source .venv/bin/activate

# Ensure logs directory exists
mkdir -p logs

# Run update pipeline
python full_knowledge_base_update.py >> logs/kb_update.log 2>&1