@echo off
rem One-time setup on Windows. Double-click it, or run it again at any time.
cd /d "%~dp0"

where docker >nul 2>nul || (echo Docker Desktop is missing. Install it from docker.com, open it, then run this again. & pause & exit /b 1)
where ollama >nul 2>nul || (echo Ollama is missing. Install it from ollama.com, then run this again. & pause & exit /b 1)
where python >nul 2>nul || (echo Python is missing. Install it from python.org, then run this again. & pause & exit /b 1)

echo [1/4] Starting PostgreSQL and MongoDB
docker compose up -d || (echo Open Docker Desktop, wait until it says running, then run this again. & pause & exit /b 1)

echo [2/4] Downloading the models, about 4 GB the first time
ollama pull gemma3:4b || (pause & exit /b 1)
ollama pull embeddinggemma || (pause & exit /b 1)

echo [3/4] Installing the Python packages
if not exist .venv python -m venv .venv
.venv\Scripts\python -m pip install -q -r requirements.txt || (pause & exit /b 1)
if not exist .env copy .env.example .env >nul

echo [4/4] Loading the mock data
timeout /t 5 >nul
.venv\Scripts\python setup_db.py || (pause & exit /b 1)

echo.
echo Ready. This window is set up for commands such as: python talk.py 3
cmd /k .venv\Scripts\activate
