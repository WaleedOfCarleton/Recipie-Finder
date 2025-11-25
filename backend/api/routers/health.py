# api/routers/health.py

from fastapi import APIRouter, Request

router = APIRouter()

@router.get("/health", summary="Health check endpoint")
def health(request: Request):
    """
    Returns status of:
    - API
    - Recipe Engine
    - Preference Model
    """

    re_engine = request.app.state.re_engine

    return {
        "status": "ok",
        "api": "running",
        "recipe_engine_loaded": re_engine.recipe_engine is not None,
        "tfidf_ready": hasattr(re_engine.recipe_engine, "tfidf_matrix"),
        "preference_model_loaded": (
            re_engine.pref_model is not None and 
            re_engine.pref_model.model is not None
        ),
        "message": "service healthy",
    }