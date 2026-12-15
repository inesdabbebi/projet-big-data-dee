import os
import re
import sys
import shutil
from pathlib import Path

source = Path("/project/phishing_backend_test")
destination = Path("/tmp/phishguard_backend")

shutil.copytree(
    source,
    destination,
    dirs_exist_ok=True,
    ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
)

engine_path = destination / "model_engine.py"
code = engine_path.read_text(encoding="utf-8-sig")

pattern = r'BASE\s*=\s*Path\(\s*r"[^"]+"\s*\)'
code, count = re.subn(
    pattern,
    'BASE = Path("/project")',
    code,
    count=1
)

if count != 1:
    raise RuntimeError(
        "Impossible de trouver la définition BASE dans model_engine.py"
    )

engine_path.write_text(code, encoding="utf-8")

# Copier le frontend dans le chemin attendu par FastAPI
frontend_source = Path("/project/index (3).html")
frontend_target = Path("/tmp/index (3).html")

if not frontend_source.is_file():
    raise FileNotFoundError(f"Frontend introuvable : {frontend_source}")

shutil.copy2(frontend_source, frontend_target)
print("Frontend PhishGuard AI disponible")

os.chdir(destination)

print("PhishGuard AI - Docker")
print("Projet : /project")
print("Backend temporaire :", destination)

os.execv(
    sys.executable,
    [
        sys.executable,
        "-m", "uvicorn",
        "app:app",
        "--host", "0.0.0.0",
        "--port", "8000"
    ]
)
