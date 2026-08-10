"""
run_all.py

Runs the whole pipeline start to finish: scrape -> clean -> build db ->
queries -> pandas comparison. This is what "end to end, no manual
copy-pasting" means for this project.

Usage:
    python run_all.py
"""

import subprocess
import sys

STEPS = ["scrape.py", "clean.py", "build_db.py", "queries.py", "compare_pandas.py"]


def main():
    for step in STEPS:
        print(f"\n{'=' * 50}\nRunning {step}\n{'=' * 50}")
        result = subprocess.run([sys.executable, step])
        if result.returncode != 0:
            print(f"{step} failed, stopping pipeline.")
            sys.exit(1)


if __name__ == "__main__":
    main()
