import sys
import os
import shutil
import importlib

print(f"Python: {sys.version}")
print(f"CWD: {os.getcwd()}")

try:
    import cv2
    print(f"OpenCV: {cv2.__version__}")
except ImportError as e:
    print(f"OpenCV Error: {e}")

try:
    import pytesseract
    print(f"Pytesseract: {pytesseract.get_tesseract_version()}")
except Exception as e:
    print(f"Pytesseract import ok, but version check failed: {e}")

# Check ocr_service logic
try:
    sys.path.append(os.getcwd())
    from ocr_service import NutriLensOCR
    ocr = NutriLensOCR()
    print(f"OCR Service Configured Tesseract: {pytesseract.pytesseract.tesseract_cmd}")
    
    if os.path.exists(pytesseract.pytesseract.tesseract_cmd) or shutil.which("tesseract"):
        print("Tesseract binary FOUND.")
    else:
        print("Tesseract binary NOT FOUND.")

except Exception as e:
    print(f"OCR Service Error: {e}")

# Check Tesseract Standard Paths
paths = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe")
]
print("\nChecking paths manually:")
for p in paths:
    exists = os.path.exists(p)
    print(f"{p}: {'FOUND' if exists else 'Missing'}")
