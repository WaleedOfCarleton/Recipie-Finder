from engine.recommendation_engine import RecommendationEngine

# Initialize engine
re = RecommendationEngine(
    data_dir="./data",
    pref_model_dir="./models",
    verbose=True
)

# Load:
# - Cleaned datasets
# - TF-IDF
# - Preference model (if exists)
re.setup()

# Run a test recommendation
results = re.recommend(
    ingredients=["chicken", "garlic"],
    mood="happy",
    temp_c=24,
    disliked_ingredients=["onion"],
    max_calories=800,
    diet_type=None,
    pref_weight=0.25,
    top_k=10
)

print("\n=== Final Recommendations ===")
print(results)