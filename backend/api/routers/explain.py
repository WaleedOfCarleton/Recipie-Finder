from fastapi import APIRouter, Request, HTTPException

router = APIRouter()

@router.get("/explain/{recipe_id}")
def explain_recipe(recipe_id: int, request: Request):
    engine = request.app.state.re_engine

    try:
        result = engine.explain(recipe_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Recipe not found")

    return {"status": "success", "data": result}
