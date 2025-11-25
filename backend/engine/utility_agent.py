"""
utility_agent.py (updated)

Advanced Utility Agent with multi-factor nutrition scoring
optimized for "General Healthy Eating" (Option A).

Functions / Classes:
- UtilityAgent: main class exposing compute_final_scores()
    - apply_filters()
    - score_nutrition_advanced()
    - compute_final_scores()

Usage:
    ua = UtilityAgent()
    df_ranked = ua.compute_final_scores(df_candidates, context_score=0.7, ...)
"""

import numpy as np
import pandas as pd
from typing import List, Optional, Dict, Any


class UtilityAgent:
    def __init__(
        self,
        w_similarity: float = 0.5,
        w_context: float = 0.3,
        w_nutrition: float = 0.2,
    ):
        """
        Initialize agent with weights for components.
        These are tunable and can be adjusted per user preference.
        """
        assert 0 <= w_similarity <= 1
        assert 0 <= w_context <= 1
        assert 0 <= w_nutrition <= 1
        s = w_similarity + w_context + w_nutrition
        if not np.isclose(s, 1.0):
            # Normalize weights to sum=1
            w_similarity /= s
            w_context /= s
            w_nutrition /= s

        self.w_similarity = w_similarity
        self.w_context = w_context
        self.w_nutrition = w_nutrition

        # Heuristic tokens considered "unhealthy" (for penalties)
        self.unhealthy_tokens = {
            "bacon", "sausage", "sugar", "french fries", "fries",
            "butter", "cream", "processed", "salad dressing", "mayonnaise",
            "fried", "deep-fried", "oil", "soda", "cola"
        }

    # ----------------------------
    # FILTERING
    # ----------------------------
    def apply_filters(
        self,
        df: pd.DataFrame,
        disliked_ingredients: Optional[List[str]] = None,
        max_calories: Optional[float] = None,
        diet_type: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Filter DataFrame according to user constraints.
        - disliked_ingredients: list of strings (case-insensitive, partial match)
        - max_calories: numeric kcal
        - diet_type: 'vegetarian', 'vegan', 'keto' (basic heuristics)
        """
        filtered = df.copy()
        print("ERROR ERROR diet_type passed in:", diet_type)
        print("type:", type(diet_type))


        # disliked ingredients
        if disliked_ingredients:
            disliked = [d.lower().strip() for d in disliked_ingredients]

            def ok_disliked(ing_list):
                if not isinstance(ing_list, (list, tuple, set)):
                    return True
                for d in disliked:
                    # partial match allowed
                    if any(d in ing for ing in ing_list):
                        return False
                return True

            filtered = filtered[filtered["ingredients_list"].apply(ok_disliked)]

        # max calories
        if max_calories is not None:
            filtered = filtered[filtered["calories"].fillna(99999) <= max_calories]

        # diet type heuristics
        if diet_type:
            dt = diet_type.lower().strip()
            print(f"DEBUG: Filtering for diet type: {dt}")
            print(f"DEBUG: Before diet filter: {len(filtered)} recipes")

            def check_diet(ingredients):
                if not isinstance(ingredients, (list, tuple)):
                    return True
                
                ingredients_text = " ".join([str(i).lower() for i in ingredients])

                if dt == "vegetarian":
                    meats = {"chicken", "beef", "pork", "fish", "mutton", "lamb", "turkey", "shrimp"}
                    has_meat = any(meat in ingredients_text for meat in meats)
                    return not has_meat
                elif dt == "vegan":
                    animal = {"chicken", "beef", "pork", "fish", "mutton", "lamb", "egg", "milk", "cheese", "butter", "yogurt", "honey"}
                    has_animal = any(animal_prod in ingredients_text for animal_prod in animal)
                    return not has_animal
                elif dt == "keto":
                    high_carb = {"rice", "bread", "pasta", "potato", "sugar", "banana", "corn"}
                    has_carb = any(carb in ingredients_text for carb in high_carb)
                    return not has_carb
                return True

            filtered = filtered[filtered["ingredients_list"].apply(check_diet)]
            print(f"DEBUG: After diet filter: {len(filtered)} recipes")

        return filtered

    # ----------------------------
    # ADVANCED NUTRITION SCORING (Option A: General Healthy Eating)
    # ----------------------------
    def score_nutrition_advanced(self, row: pd.Series) -> Dict[str, float]:
        """
        Compute a multi-component nutrition score for 'General Healthy Eating'.
        Returns a dict with component scores and final nutrition_score in [0,1].

        Expected numeric fields in row:
        - calories (kcal)
        - protein (g)
        - sugar (g)
        - fat (g)
        - saturated_fat (g)
        - sodium (mg)
        - carbs (g)

        The scoring uses heuristics inspired by general dietary guidance:
        - lower calories (moderate) preferred
        - higher protein preferred (satiety & nutrition)
        - low sugar preferred (WHO guideline ~<=25g/day ideal)
        - low saturated fat preferred (AHA guidance)
        - low sodium preferred (<2300 mg/day upper bound)
        - balanced carbs:protein ratio better than extreme carbs
        - small penalty for presence of unhealthy tokens in ingredients
        """

        # Helper to safely fetch numeric values or default
        def val(k, default=np.nan):
            v = row.get(k, default)
            try:
                if pd.isna(v):
                    return np.nan
                return float(v)
            except Exception:
                return np.nan

        calories = val("calories", np.nan)      # kcal
        protein = val("protein", 0.0)           # g
        sugar = val("sugar", np.nan)            # g
        fat = val("fat", np.nan)                # g
        sat_fat = val("saturated_fat", np.nan)  # g
        sodium = val("sodium", np.nan)          # mg
        carbs = val("carbs", np.nan)            # g

        # Component 1: Calories score
        # Ideal per-meal calories: ~400-700 (depends on user). We will reward mid-range.
        # Use a gaussian-like preference centered at 550 kcal with sigma ~200.
        if np.isnan(calories):
            calories_score = 0.5
        else:
            center = 550.0
            sigma = 200.0
            calories_score = np.exp(-0.5 * ((calories - center) / sigma) ** 2)
            calories_score = float(np.clip(calories_score, 0.0, 1.0))

        # Component 2: Protein score (higher better up to a point)
        # For general health: reward protein up to ~30-40g per meal
        protein_target = 35.0
        protein_score = float(np.clip(protein / protein_target, 0.0, 1.0)) if protein > 0 else 0.0

        # Component 3: Sugar score (lower better)
        # WHO: <25 g/day ideal. For meal, we consider <10g good.
        if np.isnan(sugar):
            sugar_score = 0.7
        else:
            sugar_threshold = 10.0
            sugar_score = 1.0 if sugar <= sugar_threshold else max(0.0, 1 - (sugar - sugar_threshold) / (50.0 - sugar_threshold))
            sugar_score = float(np.clip(sugar_score, 0.0, 1.0))

        # Component 4: Saturated fat score (lower better)
        # AHA suggests limiting sat fat; per-meal target ~ <7g good
        if np.isnan(sat_fat):
            sat_score = 0.7
        else:
            sat_target = 7.0
            sat_score = 1.0 if sat_fat <= sat_target else max(0.0, 1 - (sat_fat - sat_target) / (25.0 - sat_target))
            sat_score = float(np.clip(sat_score, 0.0, 1.0))

        # Component 5: Sodium score (lower better)
        # Upper daily ~2300 mg; per meal target ~ <700 mg
        if np.isnan(sodium):
            sodium_score = 0.7
        else:
            sodium_target = 700.0
            sodium_score = 1.0 if sodium <= sodium_target else max(0.0, 1 - (sodium - sodium_target) / (4000.0 - sodium_target))
            sodium_score = float(np.clip(sodium_score, 0.0, 1.0))

        # Component 6: Carb / protein balance (moderation)
        if np.isnan(carbs) or protein <= 0:
            carb_protein_score = 0.6
        else:
            ratio = carbs / max(1.0, protein)  # carbs per gram protein
            # Balanced meals often have ratio between ~1 and 4. Penalize extremes.
            if ratio < 1:
                carb_protein_score = float(np.clip(0.8 + 0.2 * ratio, 0.0, 1.0))  # small bonus for protein-forward
            elif ratio <= 4:
                carb_protein_score = 1.0
            else:
                carb_protein_score = float(np.clip(1.0 - (ratio - 4) / 10.0, 0.0, 1.0))

        # Component 7: Unhealthy ingredient penalty
        ingr_list = row.get("ingredients_list", []) or []
        ingr_text = " ".join([str(x).lower() for x in ingr_list])
        penalty = 0.0
        for token in self.unhealthy_tokens:
            if token in ingr_text:
                penalty += 0.08  # each match reduces score by 0.08
        penalty = float(np.clip(penalty, 0.0, 0.4))  # cap penalty

        # Combine components with weights (tuned for general healthy eating)
        weights = {
            "calories": 0.25,
            "protein": 0.30,
            "sugar": 0.12,
            "saturated_fat": 0.12,
            "sodium": 0.08,
            "carb_protein": 0.08
        }

        nutrition_score = (
            weights["calories"] * calories_score +
            weights["protein"] * protein_score +
            weights["sugar"] * sugar_score +
            weights["saturated_fat"] * sat_score +
            weights["sodium"] * sodium_score +
            weights["carb_protein"] * carb_protein_score
        )

        # apply penalty
        nutrition_score = float(np.clip(nutrition_score - penalty, 0.0, 1.0))

        # return detailed breakdown
        return {
            "nutrition_score": round(nutrition_score, 4),
            "calories_score": round(calories_score, 4),
            "protein_score": round(protein_score, 4),
            "sugar_score": round(sugar_score, 4),
            "sat_fat_score": round(sat_score, 4),
            "sodium_score": round(sodium_score, 4),
            "carb_protein_score": round(carb_protein_score, 4),
            "unhealthy_penalty": round(penalty, 4),
        }

    # ----------------------------
    # FINAL RANKING ENTRY POINT
    # ----------------------------
    def compute_final_scores(
        self,
        df: pd.DataFrame,
        context_score: float,
        disliked_ingredients: Optional[List[str]] = None,
        max_calories: Optional[float] = None,
        diet_type: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Apply filters, compute advanced nutrition scores, and combine into final_score.

        Expects df to contain 'similarity_score' column and nutrition columns.
        Returns a DataFrame sorted by final_score (desc) with additional columns:
            - nutrition_score
            - calories_score, protein_score, sugar_score, sat_fat_score, sodium_score, carb_protein_score
            - final_score
        """
        # apply filters first
        candidates = self.apply_filters(
            df,
            disliked_ingredients=disliked_ingredients,
            max_calories=max_calories,
            diet_type=diet_type
        )

        if len(candidates) == 0:
            return candidates

        # compute nutrition breakdowns
        comps = candidates.apply(self.score_nutrition_advanced, axis=1)
        # comps is a Series of dicts. Convert to DataFrame
        comps_df = pd.DataFrame(list(comps.values), index=candidates.index)

        # merge back to candidates
        merged = pd.concat([candidates, comps_df], axis=1)

        # ensure similarity score exists and is normalized (0..1)
        if "similarity_score" not in merged.columns:
            merged["similarity_score"] = 0.0
        # clip similarity just in case
        merged["similarity_score"] = merged["similarity_score"].astype(float).clip(0.0, 1.0)

        # combine into final score
        merged["final_score"] = (
            self.w_similarity * merged["similarity_score"] +
            self.w_context * float(context_score) +
            self.w_nutrition * merged["nutrition_score"]
        )

        # sort and return
        return merged.sort_values("final_score", ascending=False).reset_index(drop=True)
