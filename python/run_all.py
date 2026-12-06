"""run_all.py - one command to rebuild everything:  python python/run_all.py"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = ["generate_sample_data.py", "clean_categorise.py", "generate_sql_scripts.py", "reconcile.py", "make_reports.py", "make_diagrams.py", "build_powerbi.py", "build_preview.py"]

for s in STEPS:
    print(f"\n=== {s} ===")
    subprocess.run([sys.executable, str(HERE / s)], check=True, cwd=HERE)
print("\n=== pytest ===")
sys.exit(subprocess.run([sys.executable, "-m", "pytest", "-q", str(HERE)], cwd=HERE.parent).returncode)
