"""
recommendation_engine.py
---------------------------------------------------
Unifies:
 - Ingredient similarity (TF-IDF)
 - Nutrition scoring
 - Fuzzy logic (mood + temperature)
 - Optional Naive Bayes preference scoring
"""

import pandas as pd
from typing import List, Optional, Dict, Any

from engine.recipe_engine import RecipeEngine
from engine.fuzzy_context import FuzzyContext
from engine.utility_agent import UtilityAgent
from engine.preference_model import PreferenceModel


class RecommendationEngine:
    def __init__(
        self,
        data_dir="./data",
        pref_model_dir="./models",
        verbose=True
    ):
        self.data_dir = data_dir
        self.pref_model_dir = pref_model_dir
        self.verbose = verbose

        self.recipe_engine = None
        self.fuzzy = None
        self.utility = None
        self.pref_model = None

    # ---------------------------------------------------------
    # SETUP
    # ---------------------------------------------------------
    def setup(self, load_pref_model=True):
        if self.verbose:
            print("\n=== Initializing Recommendation Engine ===")

        # 1. Load recipe data
        self.recipe_engine = RecipeEngine(data_dir=self.data_dir, verbose=True)
        self.recipe_engine.load_data()

        # Correct function name
        self.recipe_engine.build_vectorizer()

        # 2. Fuzzy logic + Nutrition utility
        self.fuzzy = FuzzyContext()
        self.utility = UtilityAgent()

        # 3. Preference Model
        self.pref_model = PreferenceModel(data_dir=self.pref_model_dir, verbose=True)

        if load_pref_model:
            self.pref_model.load()

        if self.verbose:
            print("Setup complete.")

    # ---------------------------------------------------------
    # RECOMMENDATION PIPELINE
    # ---------------------------------------------------------
    def recommend(
        self,
        ingredients: List[str],
        mood: Optional[str],
        temp_c: Optional[float],
        user_id: Optional[str] = None,
        top_k: int = 10,
        use_pref: bool = True,
        disliked_ingredients: Optional[List[str]] = None,
        max_calories: Optional[int] = None,
        diet_type: Optional[str] = None,
        pref_weight: float = 0.25
    ) -> pd.DataFrame:

        disliked_ingredients = disliked_ingredients or []

        # -------------------------------------------------------------
        # 1. TF-IDF Ingredient Similarity
        # -------------------------------------------------------------
        sim_df = self.recipe_engine.recommend_by_ingredients(ingredients, top_k=500)

        # -------------------------------------------------------------
        # 2. Fuzzy context (mood + temperature)
        # -------------------------------------------------------------
        ctx = self.fuzzy.get_context_scores(
            mood=mood,
            temp_c=temp_c
        )
        context_score = ctx["context_score"]

        # -------------------------------------------------------------
        # 3. Nutrition + similarity scoring once
        # -------------------------------------------------------------
        final_df = self.utility.compute_final_scores(
            sim_df,
            context_score=context_score,
            disliked_ingredients=disliked_ingredients,
            max_calories=max_calories,
            diet_type=diet_type
        )

        # -------------------------------------------------------------
        # 4. Preference model (optional)
        # -------------------------------------------------------------
        if use_pref and self.pref_model.model is not None:

            pref_df = self.pref_model.predict_proba_for_recipes(final_df)

            final_df = final_df.merge(pref_df, on="id", how="left")
            final_df["prob_like"] = final_df["prob_like"].fillna(0.0)

            final_df["final_score"] = (
                (1 - pref_weight) * final_df["final_score"] +
                pref_weight * final_df["prob_like"]
            )
            if user_id:
                self.pref_model.record_view(user_id, final_df["id"].tolist())
        else:
            final_df["prob_like"] = 0.0

        # -------------------------------------------------------------
        # 5. Final sorting
        # -------------------------------------------------------------
        final_df = final_df.sort_values("final_score", ascending=False)
        return final_df.head(top_k).reset_index(drop=True)
    # ---------------------------------------------------------
    # EXPLAIN
    # ---------------------------------------------------------
    def explain(self, recipe_id: int) -> Dict[str, Any]:
        df = self.recipe_engine.recipes_df
        row = df[df["id"] == recipe_id].iloc[0]

        explanation = {
            "id": recipe_id,
            "name": row.get("name"),
            "ingredients": row.get("ingredients_list"),
            "ingredients_text": row.get("ingredients_str"),
            "nutrition": row.get("nutrition_parsed"),
            "calories": row.get("calories"),
            "protein": row.get("protein"),
            "carbs": row.get("carbs"),
            "total_fat": row.get("total_fat"),
        }

        # Add any vectorizer scoring if available
        if "similarity_score" in row:
            explanation["similarity_score"] = float(row["similarity_score"])

        if "nutrition_score" in row:
            explanation["nutrition_score"] = float(row["nutrition_score"])

        if "fuzzy_score" in row:
            explanation["fuzzy_score"] = float(row["fuzzy_score"])

        if "final_score" in row:
            explanation["final_score"] = float(row["final_score"])

        return explanation