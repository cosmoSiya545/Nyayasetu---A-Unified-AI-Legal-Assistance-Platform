@echo off
cd /d "%~dp0"
call venv\Scripts\activate
cd src
uvicorn api:app --reload --port 8001