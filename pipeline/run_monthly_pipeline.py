#!/usr/bin/env python3
"""One-command runner for local Ollama runs and GitHub Actions monthly updates."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = [
    ROOT / "pipeline" / "fetch_live_sources.py",
    ROOT / "pipeline" / "topic_model_and_report.py",
]

if not (ROOT / "data" / "reviews_corpus.json").exists():
    SCRIPTS.insert(0, ROOT / "pipeline" / "generate_review_corpus.py")


def main():
    for script in SCRIPTS:
        print(f"==> Running {script.relative_to(ROOT)} ...")
        subprocess.run([sys.executable, str(script)], check=True, cwd=str(ROOT))
    print("✓ Monthly Goa Tourism Pulse pipeline finished.")


if __name__ == "__main__":
    main()
