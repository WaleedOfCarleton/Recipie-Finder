"""
model_generation.py
----------------------------------------------------
Trains the Naive Bayes Preference Model using:
 - Cleaned recipes
 - Cleaned interactions
 - TF-IDF ingredient vectorizer

Outputs:
 models/
   ├── nb_model.pkl
   ├── tfidf_vectorizer.pkl
   ├── nutrition_scaler.pkl
"""

import os
import pandas as pd
from recipe_engine import RecipeEngine
from preference_model import PreferenceModel

DATA_DIR = "./data"
MODEL_DIR = "./models"


def train_preference_model():
    print("\n=== Loading & Preparing Cleaned Data ===")

    # 1. Load recipe & interaction data
    engine = RecipeEngine(data_dir=DATA_DIR, verbose=True)
    engine.load_data()             # loads & cleans recipes
    engine.build_vectorizer()      # builds TF-IDF inside RecipeEngine (still needed for fuzzy engine)

    recipes_df = engine.recipes_df

    if recipes_df is None or recipes_df.empty:
        print("ERROR: No recipes found. Cannot train preference model.")
        return

    print(f"Loaded {len(recipes_df)} cleaned recipes")

    # ----------------------------------------------------
    # 2. Initialize Preference Model
    # ----------------------------------------------------
    pref = PreferenceModel(
        data_dir=MODEL_DIR,
        history_path=os.path.join(DATA_DIR, "user_history.json"),
        verbose=True
    )

    # ----------------------------------------------------
    # 3. Train using user_history.json
    # ----------------------------------------------------
    print("\nraining preference model using user history...")
    pref.train(recipes_df=recipes_df)

    # If no model created (no history), skip saving
    if pref.model is None:
        print("⚠ No model was trained (insufficient history). Skipping save.")
        return

    # ----------------------------------------------------
    # 4. Save Artifacts
    # ----------------------------------------------------
    print("\nSaving Model Artifacts...")
    pref.save()

    print("\nTraining Completed Successfully!")
    print("Models saved to:", MODEL_DIR)
    print("===========================================\n")


if __name__ == "__main__":
    train_preference_model()