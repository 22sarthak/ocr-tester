import cv2
import numpy as np
import pytesseract
from PIL import Image
import re
import os
import shutil

# Windows Tesseract Check
if os.name == 'nt':
    tesseract_cmd = shutil.which("tesseract")
    if not tesseract_cmd:
        common_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe")
        ]
        for path in common_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                break

class NutriLensOCR:
    def check_quality(self, image_bytes):
        """
        Check: resolution >= 300x300, Laplacian variance > 50 (sharpness), 
        brightness mean 30-225, std deviation > 30 (contrast)
        """
        try:
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                return {"is_valid": False, "score": 0, "issues": ["Could not decode image"]}

            height, width = img.shape[:2]
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Sharpness (Laplacian variance)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # Brightness/Contrast
            mean_brightness = np.mean(gray)
            std_dev = np.std(gray)
            
            issues = []
            score = 100
            
            if width < 300 or height < 300:
                issues.append(f"Low resolution: {width}x{height} (min 300x300)")
                score -= 30
            
            if laplacian_var < 50:
                issues.append(f"Blurry image: score {laplacian_var:.1f} (min 50)")
                score -= 30
                
            if not (30 <= mean_brightness <= 225):
                issues.append(f"Poor lighting: brightness {mean_brightness:.1f} (range 30-225)")
                score -= 20
                
            if std_dev < 30:
                issues.append(f"Low contrast: {std_dev:.1f} (min 30)")
                score -= 20
                
            return {
                "is_valid": len(issues) == 0,
                "score": max(0, score),
                "issues": issues,
                "metrics": {
                    "resolution": f"{width}x{height}",
                    "sharpness": laplacian_var,
                    "brightness": mean_brightness,
                    "contrast": std_dev
                }
            }
        except Exception as e:
            return {"is_valid": False, "score": 0, "issues": [str(e)]}

    def preprocess(self, image_bytes):
        """
        Return ALL 6 variations.
        """
        nparr = np.frombuffer(image_bytes, np.uint8)
        original = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        variations = []
        
        # 1. Original Denoised
        denoised = cv2.fastNlMeansDenoisingColored(original, None, 10, 10, 7, 21)
        variations.append(("original_denoised", denoised))
        
        # 2. Contrast Enhanced (CLAHE)
        lab = cv2.cvtColor(original, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        limg = cv2.merge((cl, a, b))
        contrast = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
        variations.append(("contrast_enhanced", contrast))
        
        # 3. Sharpened
        kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
        sharpened = cv2.filter2D(original, -1, kernel)
        variations.append(("sharpened", sharpened))
        
        # 4. Deskewed
        gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
        coords = np.column_stack(np.where(gray > 0)) # Note: this simple check usually needs thresholding first to find text, but following simple logic for now
        # Better deskew for docs usually involves text detection or edge detection. 
        # Implementing robust deskew based on minAreaRect of edges
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        coords = np.column_stack(np.where(edges > 0))
        if len(coords) > 0:
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
                
            if abs(angle) > 0.5:
                (h, w) = original.shape[:2]
                center = (w // 2, h // 2)
                M = cv2.getRotationMatrix2D(center, angle, 1.0)
                deskewed = cv2.warpAffine(original, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            else:
                deskewed = original.copy()
        else:
            deskewed = original.copy()
        variations.append(("deskewed", deskewed))
        
        # 5. Adaptive Threshold
        gray_orig = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
        adaptive = cv2.adaptiveThreshold(gray_orig, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        adaptive_bgr = cv2.cvtColor(adaptive, cv2.COLOR_GRAY2BGR) # Convert to 3-channel
        variations.append(("adaptive_threshold", adaptive_bgr))
        
        # 6. Bilateral + Otsu
        bilateral = cv2.bilateralFilter(gray_orig, 9, 75, 75)
        _, otsu = cv2.threshold(bilateral, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        otsu_bgr = cv2.cvtColor(otsu, cv2.COLOR_GRAY2BGR)
        variations.append(("bilateral_otsu", otsu_bgr))
        
        return variations

    def extract_text(self, image):
        """
        Try ALL 4 Tesseract configs: --oem 3 --psm 6, psm 4, psm 11, psm 3
        """
        configs = [
            r'--oem 3 --psm 6',
            r'--oem 3 --psm 4',
            r'--oem 3 --psm 11',
            r'--oem 3 --psm 3'
        ]
        
        results = []
        best_result = None
        highest_avg_conf = -1
        
        for config in configs:
            try:
                data = pytesseract.image_to_data(image, config=config, output_type=pytesseract.Output.DICT)
                text = " ".join([x for x in data['text'] if x.strip()])
                
                conf_values = [int(c) for c in data['conf'] if c != '-1']
                avg_conf = sum(conf_values) / len(conf_values) if conf_values else 0
                
                res = {
                    "config": config,
                    "text": text,
                    "confidence": avg_conf,
                    "word_count": len(text.split()),
                    "preview": text[:50] + "..." if len(text) > 50 else text
                }
                results.append(res)
                
                # Selection Logic: Highest avg confidence AND len(text) > 20
                if len(text) > 20 and avg_conf > highest_avg_conf:
                    highest_avg_conf = avg_conf
                    best_result = res
                    
            except Exception as e:
                # Log error but continue
                results.append({"config": config, "error": str(e), "confidence": 0, "text": ""})
                
        if not best_result and results:
             # Fallback to absolute highest conf even if short text, or first one
             best_result = max(results, key=lambda x: x.get('confidence', 0))
             
        return {
            "text": best_result['text'] if best_result else "",
            "confidence": best_result['confidence'] if best_result else 0,
            "config_used": best_result['config'] if best_result else "",
            "word_count": best_result['word_count'] if best_result else 0,
            "all_configs": results
        }

    def ocr_with_preprocessing(self, image_bytes):
        """
        Run extract_text() on all 6 preprocessing variations.
        """
        variations = self.preprocess(image_bytes)
        all_attempts = []
        
        best_overall = None
        
        for name, img in variations:
            ocr_res = self.extract_text(img)
            
            attempt = {
                "variation": name,
                "confidence": ocr_res['confidence'],
                "text": ocr_res['text'],
                "config": ocr_res['config_used'],
                "preview": ocr_res['text'][:100]
            }
            all_attempts.append(attempt)
            
            # Logic: highest confidence AND len > 20 AND confidence > 40
            is_candidate = len(ocr_res['text']) > 20 and ocr_res['confidence'] > 40
            
            if is_candidate:
                if best_overall is None or ocr_res['confidence'] > best_overall['confidence']:
                    best_overall = attempt
        
        # Fallback if no candidate met strict criteria
        if best_overall is None and all_attempts:
             best_overall = max(all_attempts, key=lambda x: x['confidence'])
             
        return {
            "best_text": best_overall['text'] if best_overall else "",
            "best_confidence": best_overall['confidence'] if best_overall else 0,
            "best_variation": best_overall['variation'] if best_overall else "",
            "best_config": best_overall['config'] if best_overall else "",
            "all_attempts": all_attempts,
            "total_attempts": len(all_attempts)
        }

    def parse_ingredients(self, text):
        """
        Find 'ingredients' keyword... logic as specified.
        """
        text_lower = text.lower()
        start_idx = -1
        
        # Find start
        match = re.search(r'\bingredients\b', text_lower)
        if match:
            start_idx = match.start()
        
        if start_idx == -1:
             return {
                "ingredients": [], 
                "count": 0, 
                "allergens_detected": [], 
                "has_ingredients_section": False, 
                "raw_section": ""
            }
            
        # Extract until stop markers
        raw_section = text[start_idx:]
        # Find stop markers (double newline, 'contains', 'nutrition')
        # We need to look for these in the raw section *after* the start
        stop_patterns = [r'\n\s*\n', r'\bcontains\b', r'\bnutrition\b']
        end_idx = len(raw_section)
        
        temp_lower = raw_section.lower()
        
        for pat in stop_patterns:
            m = re.search(pat, temp_lower)
            if m and m.start() > 0: # Ensure we don't match the immediate start
                end_idx = min(end_idx, m.start())
        
        # Adjust raw_section to just the content
        # Remove the word "Ingredients" itself and colon if present
        content = raw_section[:end_idx]
        content = re.sub(r'^ingredients[:\s]*', '', content, flags=re.IGNORECASE)
        
        # Cleaning tokens
        # Split by comma or semicolon
        tokens = re.split(r'[;,]', content)
        ingredients = []
        
        processed_raw_section = content # Keep for return
        
        for t in tokens:
            t = t.strip()
            # strip parens content e.g. "niacin (vitamin B3)" -> "niacin"
            t = re.sub(r'\s*\(.*?\)', '', t)
            # strip percentages e.g. "2%"
            t = re.sub(r'\s*\d+\.?\d*%', '', t)
            # strip extra whitespace/punctuation
            t = t.strip(' .-_*•')
            if len(t) > 1:
                ingredients.append(t)
                
        # Detect allergens
        # List: milk, eggs, fish, shellfish, tree nuts, peanuts, wheat, soybeans, soy, gluten, sesame, mustard, celery, lupin
        allergen_keywords = [
            'milk', 'eggs', 'egg', 'fish', 'shellfish', 'tree nuts', 'peanuts', 'peanut', 
            'wheat', 'soybeans', 'soy', 'gluten', 'sesame', 'mustard', 'celery', 'lupin'
        ]
        
        detected = set()
        full_text_lower = content.lower()
        for a in allergen_keywords:
            if a in full_text_lower:
                # Mapping 'egg' -> 'eggs', 'soybeans' -> 'soy' for cleaner output? 
                # Keeping as is for now, or normalizing slightly
                norm = a
                if a == 'egg': norm = 'eggs'
                if a == 'soybeans': norm = 'soy'
                if a == 'peanut': norm = 'peanuts'
                detected.add(norm)
                
        return {
            "ingredients": ingredients,
            "count": len(ingredients),
            "allergens_detected": list(detected),
            "has_ingredients_section": True,
            "raw_section": processed_raw_section
        }

    def parse_nutrition(self, text):
        """
        Regex-extract all 11 fields.
        """
        fields_map = {
            "serving_size": r'serving\s+size\s+([^\n]+)',
            "calories": r'calories\s+(\d+)',
            "total_fat": r'total\s+fat\s+(\d+\.?\d*)\s*g',
            "saturated_fat": r'saturated\s+fat\s+(\d+\.?\d*)\s*g',
            "trans_fat": r'trans\s+fat\s+(\d+\.?\d*)\s*g',
            "cholesterol": r'cholesterol\s+(\d+\.?\d*)\s*mg',
            "sodium": r'sodium\s+(\d+\.?\d*)\s*mg',
            "total_carbohydrate": r'total\s+carbohydrate\s+(\d+\.?\d*)\s*g',
            "dietary_fiber": r'dietary\s+fiber\s+(\d+\.?\d*)\s*g',
            "total_sugars": r'total\s+sugars\s+(\d+\.?\d*)\s*g',
            "protein": r'protein\s+(\d+\.?\d*)\s*g'
        }
        
        results = {}
        found_count = 0
        text_lower = text.lower()
        
        for key, pattern in fields_map.items():
            match = re.search(pattern, text_lower)
            if match:
                val = match.group(1).strip()
                # Try to convert to float/int
                try:
                    if key == "serving_size":
                        results[key] = val # String for serving size
                    else:
                        results[key] = float(val)
                except:
                    results[key] = val
                found_count += 1
            else:
                results[key] = None
                
        return {
            **results,
            "extracted_fields_count": found_count,
            "extraction_rate": round((found_count / 11) * 100, 1)
        }
