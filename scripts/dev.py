"""Start Pitboard: the API on port 8000 and the desk on port 5173.

The first run creates .venv, installs the Python dependencies, and installs
the frontend packages. Later runs only start the two processes.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV_DIR = ROOT / ".venv"
if os.name == "nt":
    VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe"
    NPM = "npm.cmd"
else:
    VENV_PYTHON = VENV_DIR / "bin" / "python"
    NPM = "npm"


def main() -> None:
    _ensure_python()
    _ensure_frontend()
    print("Pitboard API   http://127.0.0.1:8000/docs")
    print("Pitboard desk  http://127.0.0.1:5173")
    print("Stop with Ctrl+C")

    api = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--reload",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        cwd=ROOT / "backend",
    )
    web = subprocess.Popen([NPM, "run", "dev"], cwd=ROOT / "frontend")
    exit_code = 0
    try:
        while True:
            if api.poll() is not None:
                exit_code = api.returncode or 1
                print("API stopped. Port 8000 may already be in use.", file=sys.stderr)
                break
            if web.poll() is not None:
                exit_code = web.returncode or 1
                print("Desk stopped. Port 5173 may already be in use.", file=sys.stderr)
                break
            time.sleep(0.4)
    except KeyboardInterrupt:
        exit_code = 0
    finally:
        _stop(api)
        _stop(web)
    raise SystemExit(exit_code)


def _ensure_python() -> None:
    if not VENV_PYTHON.exists():
        print("Creating .venv and installing Python dependencies...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])
        subprocess.check_call(
            [
                str(VENV_PYTHON),
                "-m",
                "pip",
                "install",
                "-r",
                str(ROOT / "backend" / "requirements-dev.txt"),
            ]
        )
    if Path(sys.executable).resolve() != VENV_PYTHON.resolve():
        os.execv(str(VENV_PYTHON), [str(VENV_PYTHON), *sys.argv])


def _ensure_frontend() -> None:
    if (ROOT / "frontend" / "node_modules").exists():
        return
    print("Installing frontend packages...")
    subprocess.check_call([NPM, "install"], cwd=ROOT / "frontend")


def _stop(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.call(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return
    process.terminate()


if __name__ == "__main__":
    main()
