import time
import shutil
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from typing import List, Optional
import pydantic
import os
import pytesseract

# Import services
from ocr_service import NutriLensOCR
from claims_verifier import ClaimsVerifier

app = FastAPI(title="NutriLens OCR Tester")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Services
ocr_service = NutriLensOCR()
verifier = ClaimsVerifier()

# Pydantic models for JSON verification endpoint
class VerificationRequest(pydantic.BaseModel):
    claims: List[str]
    nutrition: dict
    ingredients: dict

# --- Endpoints ---

@app.get("/")
async def read_root():
    return FileResponse("frontend/index.html")

@app.get("/api/health")
async def health_check():
    # Check if tesseract is available via pytesseract (which might be set manually)
    tesseract_available = False
    version = "unknown"
    
    # 1. Check if we can run it
    try:
        version = pytesseract.get_tesseract_version()
        tesseract_available = True
    except:
        pass
        
    status = "ok" if tesseract_available else "error"
    return {"status": status, "tesseract_version": str(version)}

@app.post("/api/extract/ingredients")
async def extract_ingredients(image: UploadFile = File(...)):
    if not shutil.which("tesseract") and not (os.name == 'nt' and os.path.exists(pytesseract.pytesseract.tesseract_cmd)):
        msg = "Tesseract not found. Please install it."
        if os.name == 'nt':
            msg += " Download from: https://github.com/UB-Mannheim/tesseract/wiki"
        else:
            msg += " Run: sudo apt-get install tesseract-ocr"
        raise HTTPException(status_code=500, detail=msg)
        
    start_time = time.time()
    contents = await image.read()
    
    # 1. Check Quality
    quality = ocr_service.check_quality(contents)
    
    # 2. OCR
    ocr_result = ocr_service.ocr_with_preprocessing(contents)
    
    # 3. Parse
    parsed = ocr_service.parse_ingredients(ocr_result["best_text"])
    
    processing_time = int((time.time() - start_time) * 1000)
    
    # Log request
    print(f"REQ: ingredients | Size: {len(contents)} | Conf: {ocr_result['best_confidence']} | Time: {processing_time}ms")
    
    return {
        "success": True,
        "quality": quality,
        "ocr": ocr_result,
        "parsed": parsed,
        "processing_time_ms": processing_time
    }

@app.post("/api/extract/nutrition")
async def extract_nutrition(image: UploadFile = File(...)):
    if not shutil.which("tesseract") and not (os.name == 'nt' and os.path.exists(pytesseract.pytesseract.tesseract_cmd)):
        msg = "Tesseract not found. Please install it."
        if os.name == 'nt':
            msg += " Download from: https://github.com/UB-Mannheim/tesseract/wiki"
        else:
            msg += " Run: sudo apt-get install tesseract-ocr"
        raise HTTPException(status_code=500, detail=msg)
        
    start_time = time.time()
    contents = await image.read()
    
    # 1. Quality
    quality = ocr_service.check_quality(contents)
    
    # 2. OCR
    ocr_result = ocr_service.ocr_with_preprocessing(contents)
    
    # 3. Parse
    parsed = ocr_service.parse_nutrition(ocr_result["best_text"])
    
    processing_time = int((time.time() - start_time) * 1000)
    
    # Log
    print(f"REQ: nutrition | Size: {len(contents)} | Conf: {ocr_result['best_confidence']} | Time: {processing_time}ms")
    
    return {
        "success": True,
        "quality": quality,
        "ocr": ocr_result,
        "parsed": parsed,
        "processing_time_ms": processing_time
    }

@app.post("/api/verify/claims")
async def verify_claims(req: VerificationRequest):
    result = verifier.verify(req.claims, req.nutrition, req.ingredients)
    return result

@app.post("/api/scan/full")
async def scan_full(
    ingredients_image: Optional[UploadFile] = File(None),
    nutrition_image: Optional[UploadFile] = File(None),
    claims: str = Form("")
):
    if not shutil.which("tesseract") and not (os.name == 'nt' and os.path.exists(pytesseract.pytesseract.tesseract_cmd)):
        msg = "Tesseract not found. Please install it."
        if os.name == 'nt':
            msg += " Download from: https://github.com/UB-Mannheim/tesseract/wiki"
        else:
            msg += " Run: sudo apt-get install tesseract-ocr"
        raise HTTPException(status_code=500, detail=msg)

    extracted_ingredients = {}
    extracted_nutrition = {}
    
    # Process Ingredients Image
    if ingredients_image:
        res = await extract_ingredients(ingredients_image)
        extracted_ingredients = res
        
    # Process Nutrition Image
    if nutrition_image:
        res = await extract_nutrition(nutrition_image)
        extracted_nutrition = res
    
    # Verify Claims
    claims_list = [c.strip() for c in claims.split(',')] if claims else []
    
    # Prepare data for verifier
    # We need to extract the 'parsed' dictionaries from the results
    ing_data = extracted_ingredients.get('parsed', {})
    nut_data = extracted_nutrition.get('parsed', {})
    
    verification_result = verifier.verify(claims_list, nut_data, ing_data)
    
    return {
        "ingredients": extracted_ingredients,
        "nutrition": extracted_nutrition,
        "claims_verification": verification_result
    }

# Mount static files separately if needed, but for now assuming standalone local use
# or handled by GET / path for the simple index.html
