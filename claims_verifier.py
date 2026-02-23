class ClaimsVerifier:
    def verify(self, claims_list, nutrition_data, ingredients_data):
        """
        verify(claims_list, nutrition_data, ingredients_data) -> dict
        Includes FDA thresholds and ingredient checks.
        """
        
        # Normalize claims
        # claims_list comes as a string from the frontend or a list
        if isinstance(claims_list, str):
            claims = [c.strip() for c in claims_list.split(',')]
        else:
            claims = claims_list
            
        verifications = []
        summary = {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "misleading": 0,
            "unverifiable": 0,
            "accuracy_score": 0,
            "overall_verdict": "UNKNOWN"
        }
        
        # Helper to safely get nutrition value (default to 0 if None, but track if missing)
        def get_nut(key):
            val = nutrition_data.get(key)
            if val is None: return None
            try: return float(val)
            except: return None

        ingredients_lower = [i.lower() for i in ingredients_data.get('ingredients', [])]

        for raw_claim in claims:
            if not raw_claim: continue
            
            claim_norm = raw_claim.lower()
            result = {
                "claim": raw_claim, 
                "status": "UNVERIFIABLE", 
                "category": "other", 
                "reasoning": "Could not match claim to known rules.", 
                "evidence": [], 
                "confidence": 0, 
                "suggestion": None
            }
            
            # --- FDA THRESHOLDS ---
            
            # Calorie Checks
            if "calorie free" in claim_norm:
                cal = get_nut("calories")
                if cal is not None:
                    if cal <= 5: result.update({"status": "CORRECT", "reasoning": f"Calories {cal} <= 5."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Calories {cal} > 5."})
                else: result["reasoning"] = "Calories not found in nutrition data."

            elif "low calorie" in claim_norm:
                cal = get_nut("calories")
                if cal is not None:
                    if cal <= 40: result.update({"status": "CORRECT", "reasoning": f"Calories {cal} <= 40."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Calories {cal} > 40."})
                else: result["reasoning"] = "Calories not found."

            # Fat Checks
            elif "fat free" in claim_norm:
                fat = get_nut("total_fat")
                if fat is not None:
                    if fat <= 0.5: result.update({"status": "CORRECT", "reasoning": f"Total fat {fat}g <= 0.5g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Total fat {fat}g > 0.5g."})
                else: result["reasoning"] = "Total fat not found."

            elif "low fat" in claim_norm:
                fat = get_nut("total_fat")
                if fat is not None:
                    if fat <= 3: result.update({"status": "CORRECT", "reasoning": f"Total fat {fat}g <= 3g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Total fat {fat}g > 3g."})
                else: result["reasoning"] = "Total fat not found."
            
            elif "saturated fat free" in claim_norm:
                sat = get_nut("saturated_fat")
                if sat is not None:
                    if sat <= 0.5: result.update({"status": "CORRECT", "reasoning": f"Saturated fat {sat}g <= 0.5g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Saturated fat {sat}g > 0.5g."})
                else: result["reasoning"] = "Saturated fat not found."
            
            elif "low saturated fat" in claim_norm:
                sat = get_nut("saturated_fat")
                if sat is not None:
                    if sat <= 1: result.update({"status": "CORRECT", "reasoning": f"Saturated fat {sat}g <= 1g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Saturated fat {sat}g > 1g."})
                else: result["reasoning"] = "Saturated fat not found."

            # Sugar Checks
            elif "sugar free" in claim_norm:
                sugar = get_nut("total_sugars")
                if sugar is not None:
                    if sugar <= 0.5: result.update({"status": "CORRECT", "reasoning": f"Total sugars {sugar}g <= 0.5g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Total sugars {sugar}g > 0.5g."})
                else: result["reasoning"] = "Total sugars not found."
            
            elif "low sugar" in claim_norm:
                sugar = get_nut("total_sugars")
                if sugar is not None:
                    if sugar <= 5: result.update({"status": "CORRECT", "reasoning": f"Total sugars {sugar}g <= 5g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Total sugars {sugar}g > 5g."})
                else: result["reasoning"] = "Total sugars not found."

            # Sodium Checks
            elif "sodium free" in claim_norm:
                sod = get_nut("sodium")
                if sod is not None:
                    if sod <= 5: result.update({"status": "CORRECT", "reasoning": f"Sodium {sod}mg <= 5mg."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Sodium {sod}mg > 5mg."})
                else: result["reasoning"] = "Sodium not found."
            
            elif "very low sodium" in claim_norm:
                sod = get_nut("sodium")
                if sod is not None:
                    if sod <= 35: result.update({"status": "CORRECT", "reasoning": f"Sodium {sod}mg <= 35mg."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Sodium {sod}mg > 35mg."})
                else: result["reasoning"] = "Sodium not found."
            
            elif "low sodium" in claim_norm:
                sod = get_nut("sodium")
                if sod is not None:
                    if sod <= 140: result.update({"status": "CORRECT", "reasoning": f"Sodium {sod}mg <= 140mg."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Sodium {sod}mg > 140mg."})
                else: result["reasoning"] = "Sodium not found."

            # Protein Checks
            elif "high protein" in claim_norm:
                prot = get_nut("protein")
                if prot is not None:
                    if prot >= 10: result.update({"status": "CORRECT", "reasoning": f"Protein {prot}g >= 10g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Protein {prot}g < 10g."})
                else: result["reasoning"] = "Protein not found."

            elif "good source of protein" in claim_norm or "source of protein" in claim_norm:
                prot = get_nut("protein")
                if prot is not None:
                    if prot >= 5: result.update({"status": "CORRECT", "reasoning": f"Protein {prot}g >= 5g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Protein {prot}g < 5g."})
                else: result["reasoning"] = "Protein not found."

            # Fiber Checks
            elif "high fiber" in claim_norm:
                fib = get_nut("dietary_fiber")
                if fib is not None:
                    if fib >= 5: result.update({"status": "CORRECT", "reasoning": f"Dietary fiber {fib}g >= 5g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Dietary fiber {fib}g < 5g."})
                else: result["reasoning"] = "Dietary fiber not found."

            elif "good source of fiber" in claim_norm:
                fib = get_nut("dietary_fiber")
                if fib is not None:
                    if fib >= 2.5: result.update({"status": "CORRECT", "reasoning": f"Dietary fiber {fib}g >= 2.5g."})
                    else: result.update({"status": "INCORRECT", "reasoning": f"Dietary fiber {fib}g < 2.5g."})
                else: result["reasoning"] = "Dietary fiber not found."

            # --- INGREDIENT BASED CHECKS ---
            
            elif "natural" in claim_norm or "all natural" in claim_norm:
                forbidden = [
                    "aspartame", "sucralose", "acesulfame", "artificial flavor", "artificial color", "msg", 
                    "high fructose corn syrup", "sodium benzoate", "potassium sorbate", "tbhq", "bha", "bht", 
                    "red 40", "yellow 5", "yellow 6", "blue 1", "blue 2"
                ]
                found_banned = [f for f in forbidden if any(f in ing for ing in ingredients_lower)]
                
                if found_banned:
                    result.update({"status": "INCORRECT", "reasoning": f"Contains artificial ingredients: {', '.join(found_banned)}"})
                elif ingredients_lower:
                    result.update({"status": "CORRECT", "reasoning": "No artificial ingredients found from list."})
                else:
                    result.update({"status": "UNVERIFIABLE", "reasoning": "No ingredients parsed."})

            elif "no preservatives" in claim_norm:
                forbidden = [
                    "sodium benzoate", "potassium sorbate", "calcium propionate", "sodium nitrite", 
                    "sodium nitrate", "sulfur dioxide", "tbhq", "bha", "bht"
                ]
                found_banned = [f for f in forbidden if any(f in ing for ing in ingredients_lower)]
                
                if found_banned:
                    result.update({"status": "INCORRECT", "reasoning": f"Contains preservatives: {', '.join(found_banned)}"})
                elif ingredients_lower:
                    result.update({"status": "CORRECT", "reasoning": "No preservatives found from list."})
                else:
                    result.update({"status": "UNVERIFIABLE", "reasoning": "No ingredients parsed."})
            
            elif "gluten free" in claim_norm:
                forbidden = ["wheat", "barley", "rye", "malt"] # Base grains
                # Exact user spec: wheat, barley, rye, malt, wheat flour, wheat starch
                forbidden_extended = ["wheat", "barley", "rye", "malt", "wheat flour", "wheat starch"]
                
                found_banned = [f for f in forbidden_extended if any(f in ing for ing in ingredients_lower)]
                
                if found_banned:
                    result.update({"status": "INCORRECT", "reasoning": f"Contains gluten sources: {', '.join(found_banned)}"})
                elif ingredients_lower:
                    if "oats" in ingredients_lower: # Warning for oats without certification
                         result.update({"status": "MISLEADING", "reasoning": "Contains oats but no gluten ingredients found (risk of cross-contamination if not certified)."})
                    else:
                        result.update({"status": "CORRECT", "reasoning": "No gluten ingredients found."})
                else: 
                     result.update({"status": "UNVERIFIABLE", "reasoning": "No ingredients parsed."})
            
            else:
                 # Try to match keyword if simpler claim e.g. "Protein" -> maybe they mean high protein? 
                 # User spec: "Claim matching: normalize to lowercase, match keywords (calorie, fat, sugar, protein, sodium, fiber, gluten, natural, preservative)"
                 # This implies if I see "protein", I should maybe guess? But better to leave as unverifiable if not specific.
                 # Actually, let's try to be smart about partial matches if not handled above.
                 if "protein" in claim_norm:
                     result.update({"suggestion": "Did you mean 'High protein' or 'Good source of protein'?"})
                 elif "fat" in claim_norm:
                     result.update({"suggestion": "Did you mean 'Low fat' or 'Fat free'?"})
                 elif "sugar" in claim_norm:
                     result.update({"suggestion": "Did you mean 'Sugar free' or 'Low sugar'?"})
            
            verifications.append(result)
            
        # Summary
        summary["total"] = len(verifications)
        summary["correct"] = sum(1 for v in verifications if v["status"] == "CORRECT")
        summary["incorrect"] = sum(1 for v in verifications if v["status"] == "INCORRECT")
        summary["misleading"] = sum(1 for v in verifications if v["status"] == "MISLEADING")
        summary["unverifiable"] = sum(1 for v in verifications if v["status"] == "UNVERIFIABLE")
        
        if summary["total"] > 0:
            summary["accuracy_score"] = int((summary["correct"] / summary["total"]) * 100)
        else:
            summary["accuracy_score"] = 0
            
        return {
            "verifications": verifications,
            "summary": summary
        }
