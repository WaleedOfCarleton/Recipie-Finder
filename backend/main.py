# api/main.py
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

# Routers
from api.routers import recommend as recommend_router_module
from api.routers import health as health_router_module
from api.routers import explain as explain_router_module
from api.routers import history as history_router_module


# Configuration
from api.core.config import DATA_DIR_STR, MODEL_DIR_STR

# Ensure project root on sys.path so we can import engine modules
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import engine AFTER path injection
from engine.recommendation_engine import RecommendationEngine


# ------------------------------------------------------
# FastAPI App Setup
# ------------------------------------------------------
app = FastAPI(title="AI Recipe Recommender API")

# Enable CORS — open for now (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # change in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------
# Create singleton recommendation engine
# ------------------------------------------------------
RE_ENGINE = RecommendationEngine(
    data_dir=DATA_DIR_STR,
    pref_model_dir=MODEL_DIR_STR,
    verbose=False
)


# ------------------------------------------------------
# Startup: Load model & vectorizer ONCE
# ------------------------------------------------------
@app.on_event("startup")
def on_startup():
    """
    Initializes the recommendation engine when FastAPI starts.
    Ensures heavy loading happens only once.
    """
    RE_ENGINE.setup(load_pref_model=True)

    # Attach engine globally for use inside routers
    app.state.re_engine = RE_ENGINE


# ------------------------------------------------------
# Register routers
# ------------------------------------------------------
app.include_router(recommend_router_module.router, prefix="/api")
app.include_router(health_router_module.router, prefix="/api")
app.include_router(explain_router_module.router, prefix="/api")
app.include_router(history_router_module.router, prefix="/api")


# ------------------------------------------------------
# Root test
# ------------------------------------------------------
@app.get("/")
def root():
    return {"msg": "AI Recipe Recommender API is running"}