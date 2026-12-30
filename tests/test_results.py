"""Every table in the README and the report must come from the saved result files."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_tables_match_results():
    run = subprocess.run(
        [sys.executable, "bench/tables.py", "--check"],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stdout + run.stderr


def test_policy_is_the_calibrated_one():
    import json

    used = json.loads((ROOT / "docdefer/policy.json").read_text())
    chosen = json.loads((ROOT / "results/calibration-4b-q4.json").read_text())
    assert used["threshold"] == chosen["thresholds"]["docdefer|0.02|careful"]["threshold"]
