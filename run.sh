#!/bin/bash
if command -v apt-get &> /dev/null; then
    sudo apt-get install -y tesseract-ocr
elif command -v brew &> /dev/null; then
    brew install tesseract
fi
pip install -r requirements.txt
echo "Open http://localhost:8100"
uvicorn main:app --host 0.0.0.0 --port 8100 --reload
