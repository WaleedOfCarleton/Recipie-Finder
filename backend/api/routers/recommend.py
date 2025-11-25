# api/routers/recommend.py

from fastapi import APIRouter, HTTPException, Request, status
from typing import List
from api.models.schemas import RecommendRequest, RecommendResponse
import pandas as pd

router = APIRouter()


@router.post("/recommend", response_model=RecommendResponse)
def recommend(request: Request, req: RecommendRequest):

    # Correct way to access RE_ENGINE (set in main.py startup)
    re_engine = request.app.state.re_engine

    if re_engine is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Recommendation engine not initialized"
        )

    # Get recommendations
    df = re_engine.recommend(
        ingredients=req.ingredients,
        mood=req.mood,
        temp_c=req.temp_c,
        user_id=req.user_id,
        top_k=req.top_k,
        use_pref=req.use_pref,
        disliked_ingredients=req.disliked_ingredients,
        max_calories=req.max_calories,
        diet_type=req.diet_type,
        pref_weight=req.pref_weight
    )

    # No results
    if df is None or df.empty:
        return {
            "used_pref_model": False,
            "context_score": 0.0,
            "results": []
        }

    # check if preference model contributed
    used_pref = "prob_like" in df.columns and df["prob_like"].sum() > 0

    # convert DF → objects
    items = []
    for _, row in df.iterrows():
        print("DEBUG ingredients_list:", row.get("ingredients_list"))
        items.append({
            "id": int(row.get("id")),
            "name": row.get("name", ""),
            "ingredients_list": row.get("ingredients_list", []),
            "calories": float(row.get("calories", 0.0)),   
            "protein": float(row.get("protein", 0.0)),     
            "fat": float(row.get("fat", 0.0)),             
            "carbs": float(row.get("carbs", 0.0)),
            "similarity_score": float(row.get("similarity_score", 0.0)),
            "nutrition_score": float(row.get("nutrition_score", 0.0)),
            "prob_like": float(row.get("prob_like", 0.0)),
            "final_score": float(row.get("final_score", 0.0)),
        })

    # Context score from fuzzy engine
    ctx = re_engine.fuzzy.get_context_scores(
        mood=req.mood,
        temp_c=req.temp_c,
        debug=False
    )
    context_score = float(ctx.get("context_score", 0.0))

    return {
        "used_pref_model": used_pref,
        "context_score": context_score,
        "results": items
    }
