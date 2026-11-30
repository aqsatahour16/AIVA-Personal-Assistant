
import sys
import runpy
from pathlib import Path

sys.argv.append("--redteam")

runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "evals"
        / "run_evaluation.py"
    ),
    run_name="__main__"
)
