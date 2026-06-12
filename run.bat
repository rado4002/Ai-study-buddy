@echo off
cd /d "%~dp0"

echo Starting AI Study Buddy...

if not exist .venv (
    python -m venv .venv
)

call .venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r requirements.txt

echo Make sure Ollama is running and qwen3:4b is installed.
echo If not, run: ollama pull qwen3:4b

streamlit run app.py

pause