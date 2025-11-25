# api/core/config.py
from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parents[2]  # project root
DATA_DIR = ROOT_DIR / "data"
MODEL_DIR = ROOT_DIR / "models"

# optional: user-visible file paths (as strings)
DATA_DIR_STR = str(DATA_DIR)
MODEL_DIR_STR = str(MODEL_DIR)
