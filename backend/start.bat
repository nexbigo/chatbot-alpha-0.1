@echo off
REM Start script for backend server (Windows)

REM Activate virtual environment if it exists
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM Create data directory for RAG
if not exist data mkdir data

REM Run the server
python main.py
