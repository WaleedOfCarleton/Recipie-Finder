"""
recipe_engine.py
----------------------------------------------------
Handles:
 - Loading raw or cleaned dataset
 - Cleaning only once
 - Saving cleaned CSVs
 - Extracting numeric nutrition fields
 - TF-IDF vectorization for ingredient similarity
"""

import os
import ast
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class RecipeEngine:
    def __init__(self, data_dir: str = "./data", verbose: bool = True):
        self.data_dir = data_dir
        self.verbose = verbose

        # File paths
        self.raw_recipes_path = os.path.join(data_dir, "RAW_recipes.csv")
        self.raw_interactions_path = os.path.join(data_dir, "RAW_interactions.csv")

        self.clean_recipes_path = os.path.join(data_dir, "RAW_recipes_clean.csv")
        self.clean_interactions_path = os.path.join(data_dir, "RAW_interactions_clean.csv")

        # Dataframes
        self.recipes_df = None
        self.interactions_df = None

        # NLP vectorizer & matrix
        self.vectorizer = None
        self.ingredient_vectors = None

    # ----------------------------------------------------
    # MAIN LOADING ENTRY POINT
    # ----------------------------------------------------
    def load_data(self):
        """
        Loads cleaned dataset if exists.
        If not found: loads raw dataset, cleans it, saves cleaned version.
        """

        # CASE 1 — Clean files already exist
        if os.path.exists(self.clean_recipes_path) and os.path.exists(self.clean_interactions_path):

            if self.verbose:
                print("[RecipeEngine] Clean dataset found. Loading cleaned CSV files...")

            self.recipes_df = pd.read_csv(self.clean_recipes_path)
            self.interactions_df = pd.read_csv(self.clean_interactions_path)

            # Convert ingredients_list back to Python list
            self.recipes_df["ingredients_list"] = self.recipes_df["ingredients_list"].apply(
                lambda x: ast.literal_eval(x)
            )

            # Convert nutrition_parsed back to dict
            self.recipes_df["nutrition_parsed"] = self.recipes_df["nutrition_parsed"].apply(
                lambda x: ast.literal_eval(x)
            )

            return  # Clean data loaded successfully

        # ----------------------------------------------------
        # CASE 2 — No clean files → load raw & clean
        # ----------------------------------------------------
        if self.verbose:
            print("[RecipeEngine] Clean dataset NOT found. Loading raw files...")

        self.recipes_df = pd.read_csv(self.raw_recipes_path)
        self.interactions_df = pd.read_csv(self.raw_interactions_path)

        # Clean data
        self.clean_data()

        # Save cleaned files
        if self.verbose:
            print("[RecipeEngine] Saving cleaned datasets...")

        self.recipes_df.to_csv(self.clean_recipes_path, index=False)
        self.interactions_df.to_csv(self.clean_interactions_path, index=False)

        if self.verbose:
            print("[RecipeEngine] Cleaned dataset saved and cached!")

    # ----------------------------------------------------
    # CLEANING STEP (RUNS ONLY FIRST TIME)
    # ----------------------------------------------------
    def clean_data(self):
        """
        Cleans raw dataset (one-time operation).
        """

        if self.verbose:
            print("[RecipeEngine] Cleaning raw dataset for the first time...")

        df = self.recipes_df.copy()

        # -----------------------------
        # Parse ingredient list
        # -----------------------------
        df["ingredients_list"] = df["ingredients"].apply(
            lambda x: ast.literal_eval(x) if isinstance(x, str) else []
        )

        # Create ingredient string for TF-IDF
        df["ingredients_str"] = df["ingredients_list"].apply(lambda lst: " ".join(lst))

        # -----------------------------
        # Parse nutrition list → dict
        # -----------------------------
        def parse_nutrition(x):
            try:
                arr = ast.literal_eval(x)
                if not isinstance(arr, list):
                    return {}
            except:
                return {}

            return {
                "calories": arr[0] if len(arr) > 0 else 0,
                "total_fat": arr[1] if len(arr) > 1 else 0,
                "sugar": arr[2] if len(arr) > 2 else 0,
                "sodium": arr[3] if len(arr) > 3 else 0,
                "protein": arr[4] if len(arr) > 4 else 0,
                "saturated_fat": arr[5] if len(arr) > 5 else 0,
                "carbs": arr[6] if len(arr) > 6 else 0,
            }

        df["nutrition_parsed"] = df["nutrition"].apply(parse_nutrition)

        # -----------------------------
        # Extract numeric nutrition columns
        # -----------------------------
        df["calories"] = df["nutrition_parsed"].apply(lambda d: d.get("calories", 0))
        df["total_fat"] = df["nutrition_parsed"].apply(lambda d: d.get("total_fat", 0))
        df["sugar"] = df["nutrition_parsed"].apply(lambda d: d.get("sugar", 0))
        df["sodium"] = df["nutrition_parsed"].apply(lambda d: d.get("sodium", 0))
        df["protein"] = df["nutrition_parsed"].apply(lambda d: d.get("protein", 0))
        df["saturated_fat"] = df["nutrition_parsed"].apply(lambda d: d.get("saturated_fat", 0))
        df["carbs"] = df["nutrition_parsed"].apply(lambda d: d.get("carbs", 0))

        # -----------------------------
        # Final cleaned dataset
        # -----------------------------
        self.recipes_df = df

    # ----------------------------------------------------
    # TF-IDF VECTORIZER
    # ----------------------------------------------------
    def build_vectorizer(self):
        """
        Build TF-IDF vectorizer for matching ingredients.
        """

        if self.verbose:
            print("[RecipeEngine] Building TF-IDF matrix...")

        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.ingredient_vectors = self.vectorizer.fit_transform(self.recipes_df["ingredients_str"])

    # ----------------------------------------------------
    # Similarity Recommender
    # ----------------------------------------------------
    def recommend_by_ingredients(self, ingredients, top_k=20):
        """
        Recommends recipes based on ingredient similarity.
        """

        if not ingredients:
            return None

        query = " ".join([i.lower().strip() for i in ingredients])
        query_vec = self.vectorizer.transform([query])

        sims = cosine_similarity(query_vec, self.ingredient_vectors).flatten()
        self.recipes_df["similarity_score"] = sims

        # Sort & return top-k
        return (
            self.recipes_df.sort_values("similarity_score", ascending=False)
            .head(top_k)
            .reset_index(drop=True)
        )
