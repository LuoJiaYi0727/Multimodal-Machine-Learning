"""Prepare demonstration copies without modifying the source library."""
import shutil
from pathlib import Path

from src.config import DATA, DEMO


def demo_files() -> Path:
    DEMO.mkdir(parents=True, exist_ok=True)
    keys = ("1512.03385", "1706.03762", "1707.06347", "2103.00020", "2006.11239", "2406.09246")
    for key in keys:
        paper = next((DATA / "papers").glob(key + " *.pdf"), None)
        if paper and not any(DEMO.rglob(paper.name)):
            shutil.copy2(paper, DEMO / paper.name)
    return DEMO
