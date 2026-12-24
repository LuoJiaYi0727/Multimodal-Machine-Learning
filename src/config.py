"""Shared paths are relative to the project, independent of the working directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"
MODELS = ROOT / "models"
DATA = ROOT / "data"
DEMO = DATA / "demo"
STORAGE = ROOT / "storage"

TEXT = "paraphrase-multilingual-MiniLM-L12-v2"
CN = "chinese-clip-vit-base-patch16"
EN = "clip-vit-base-patch32"
