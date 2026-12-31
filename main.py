"""Run Experiment 2 from the course root, preserving user-supplied relative paths."""
from pathlib import Path
import runpy
import sys


if __name__ == "__main__":
    experiment = Path(__file__).resolve().parent / "Experiment2-Local-Literature-and-Image-Management"
    sys.path.insert(0, str(experiment))
    runpy.run_path(str(experiment / "main.py"), run_name="__main__")
