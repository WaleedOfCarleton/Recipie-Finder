# api/routers/history.py
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from pathlib import Path
import json
from datetime import datetime

router = APIRouter()

# HISTORY_FILE = Path("data/user_history.json")
BASE_DIR = Path(__file__).resolve().parent.parent.parent
HISTORY_FILE = BASE_DIR / "data" / "user_history.json"


# Ensure file exists
if not HISTORY_FILE.exists():
    HISTORY_FILE.write_text(json.dumps({"users": {}}))


def load_history():
    return json.loads(HISTORY_FILE.read_text())


def save_history(data):
    HISTORY_FILE.write_text(json.dumps(data, indent=4))


@router.post("/history/add")
def add_history(entry: Dict[str, Any]):
    """
    Expected body:
    {
        "user_id": "1",
        "ingredients": ["chicken", "garlic"],
        "mood": "happy",
        "temp_c": 24,
        "recipe_id": 12345
    }
    """
    if "user_id" not in entry:
        raise HTTPException(status_code=400, detail="Missing user_id")

    data = load_history()
    user_id = str(entry["user_id"])

    entry["timestamp"] = datetime.now().isoformat()

    if user_id not in data["users"]:
        data["users"][user_id] = []

    data["users"][user_id].append(entry)
    save_history(data)

    return {"status": "success", "saved": entry}


@router.get("/history/{user_id}")
def get_user_history(user_id: str) -> List[Dict[str, Any]]:
    data = load_history()
    return data["users"].get(user_id, [])