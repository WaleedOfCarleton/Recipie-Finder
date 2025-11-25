"""
preference_model.py (Sparse + Memory Safe Version)
----------------------------------------------------
Trains Naive Bayes without converting TF–IDF to dense matrix.
"""

import os
import json
import pickle
import numpy as np
import pandas as pd
from typing import Optional
from scipy.sparse import hstack, csr_matrix
from sklearn.naive_bayes import BernoulliNB
from sklearn.preprocessing import MinMaxScaler


class PreferenceModel:
    def __init__(self, data_dir="./models", history_path="./data/user_history.json", verbose=True):
        self.data_dir = data_dir
        self.history_path = history_path
        self.verbose = verbose

        self.model: Optional[BernoulliNB] = None
        self.vectorizer = None
        self.scaler = MinMaxScaler()

        self.model_path = os.path.join(data_dir, "nb_model.pkl")
        self.vectorizer_path = os.path.join(data_dir, "tfidf_vectorizer.pkl")
        self.scaler_path = os.path.join(data_dir, "nutrition_scaler.pkl")

        os.makedirs(data_dir, exist_ok=True)

    # -----------------------------------------------------------
    # LOAD JSON HISTORY
    # -----------------------------------------------------------
    def load_user_history(self) -> pd.DataFrame:
        if not os.path.exists(self.history_path):
            if self.verbose:
                print("[PreferenceModel] No history file found.")
            return pd.DataFrame(columns=["user_id", "recipe_id"])

        with open(self.history_path, "r") as f:
            data = json.load(f)

        rows = []
        for user, entries in data.get("users", {}).items():
            for e in entries:
                rows.append({
                    "user_id": user,
                    "recipe_id": int(e["recipe_id"]),
                    "like": 1
                })

        df = pd.DataFrame(rows)

        if self.verbose:
            print(f"[PreferenceModel] Loaded {len(df)} historical interactions")

        return df

    # -----------------------------------------------------------
    # TRAIN MODEL USING HISTORICAL DATA
    # -----------------------------------------------------------
    def train(self, recipes_df: pd.DataFrame):

        interactions_df = self.load_user_history()
        if interactions_df.empty:
            print("[PreferenceModel] No user history found → skipping model training")
            return

        # Merge with recipe table
        merged = interactions_df.merge(
            recipes_df,
            left_on="recipe_id",
            right_on="id",
            how="inner"
        )

        if merged.empty:
            print("[PreferenceModel] No recipe IDs match history → cannot train.")
            return

        # -----------------------------------------------------------
        # SYNTHETIC NEGATIVE SAMPLES
        # -----------------------------------------------------------
        if merged["like"].nunique() == 1:
            if self.verbose:
                print("[PreferenceModel] ONLY positive samples found → adding synthetic negatives.")

            negative_sample_count = min(25, len(recipes_df))
            neg_samples = recipes_df.sample(negative_sample_count).copy()

            neg_samples["like"] = 0
            neg_samples["recipe_id"] = neg_samples["id"]

            merged = pd.concat([merged, neg_samples], ignore_index=True)

        if self.verbose:
            print(f"[PreferenceModel] Training on {len(merged)} samples.")

        # -----------------------------------------------------------
        # TF-IDF INGREDIENTS
        # -----------------------------------------------------------
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            min_df=2,
            max_features=5000
        )

        X_ing = self.vectorizer.fit_transform(
            merged["ingredients_str"].fillna("")
        )

        # -----------------------------------------------------------
        # NUTRITION FEATURES → sparse
        # -----------------------------------------------------------
        nut_cols = ["calories", "total_fat", "sugar", "sodium",
                    "protein", "saturated_fat", "carbs"]

        X_nut = merged[nut_cols].fillna(0)
        X_nut_scaled = self.scaler.fit_transform(X_nut)

        # Convert nutrition to sparse
        X_nut_sparse = csr_matrix(X_nut_scaled)

        # Combine (SPARSE)
        X = hstack([X_ing, X_nut_sparse], format="csr")
        y = merged["like"].values

        # -----------------------------------------------------------
        # TRAIN NAIVE BAYES
        # -----------------------------------------------------------
        self.model = BernoulliNB()
        self.model.fit(X, y)

        if self.verbose:
            print("[PreferenceModel] Training complete!")

    # -----------------------------------------------------------
    # SAVE ARTIFACTS
    # -----------------------------------------------------------
    def save(self):
        pickle.dump(self.model, open(self.model_path, "wb"))
        pickle.dump(self.vectorizer, open(self.vectorizer_path, "wb"))
        pickle.dump(self.scaler, open(self.scaler_path, "wb"))

        if self.verbose:
            print("[PreferenceModel] Model + vectorizer + scaler saved")

    # -----------------------------------------------------------
    # LOAD MODEL
    # -----------------------------------------------------------
    def load(self):
        if os.path.exists(self.model_path):
            self.model = pickle.load(open(self.model_path, "rb"))
            self.vectorizer = pickle.load(open(self.vectorizer_path, "rb"))
            self.scaler = pickle.load(open(self.scaler_path, "rb"))

            if self.verbose:
                print("Preference Model Loaded.")
        else:
            if self.verbose:
                print("[PreferenceModel] No saved model found")

    # -----------------------------------------------------------
    # PREDICT PROBABILITY A USER WILL LIKE A RECIPE
    # -----------------------------------------------------------
    def predict_proba_for_recipes(self, recipes_df):
        if self.model is None:
            raise RuntimeError("Preference Model not loaded.")

        X_ing = self.vectorizer.transform(
            recipes_df["ingredients_str"].fillna("")
        )

        nut_cols = ["calories", "total_fat", "sugar", "sodium",
                    "protein", "saturated_fat", "carbs"]

        X_nut_scaled = self.scaler.transform(
            recipes_df[nut_cols].fillna(0)
        )

        X = hstack([X_ing, csr_matrix(X_nut_scaled)], format="csr")

        # Avoid index error: if model has only 1 class, prob_like = all zeros
        probs = (
            self.model.predict_proba(X)[:, 1]
            if self.model.class_count_.shape[0] == 2
            else np.zeros(len(recipes_df))
        )

        return pd.DataFrame({
            "id": recipes_df["id"],
            "prob_like": probs
        })

    # -----------------------------------------------------------
    # RECORD VIEW (OPTIONAL FUTURE EXPANSION)
    # -----------------------------------------------------------
    def record_view(self, user_id, recipe_ids):
        """Append views to user_history.json for future retraining."""

        if not os.path.exists(self.history_path):
            data = {"users": {}}
        else:
            with open(self.history_path, "r") as f:
                data = json.load(f)

        data.setdefault("users", {})
        data["users"].setdefault(str(user_id), [])

        for rid in recipe_ids:
            data["users"][str(user_id)].append({
                "recipe_id": str(rid)
            })

        with open(self.history_path, "w") as f:
            json.dump(data, f, indent=4)

        if self.verbose:
            print(f"[PreferenceModel] Recorded {len(recipe_ids)} views for user {user_id}")