@echo off
pip install -r requirements.txt
echo Open http://localhost:8100
uvicorn main:app --host 0.0.0.0 --port 8100 --reload
pause
