@echo off
REM do not echo every command. (Only python output)

REM Move to project directory (two levels up)
cd /d "%~dp0..\.."

REM Activate virtual environment if needed
call .venv\Scripts\activate

REM Run update pipeline
REM python full_knowledge_base_update.py

REM Ensure logs folder exists
if not exist logs mkdir logs

REM Run update pipeline with logging
python full_knowledge_base_update.py >> logs\kb_update.log 2>&1

REM How to Automate the process:
REM Open Task Scheduler
REM Create Task
REM Triggers: Weekly, Select Day and Time
REM Actions: Program: cmd.exe, Arguments: /c "C:\path\to\run_kb_update.bat"