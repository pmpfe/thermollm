#!/usr/bin/env python3
"""Launcher simplificado multiplataforma (Linux / Windows / macOS) para «Conquistar o tempo»."""

from __future__ import annotations

import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _venv_python(vdir: Path) -> Path:
    if sys.platform == "win32":
        return vdir / "Scripts" / "python.exe"
    return vdir / "bin" / "python"


def _find_or_create_venv() -> Path:
    for cand in (ROOT / ".venv", ROOT / "build" / "perf" / ".venv"):
        py = _venv_python(cand)
        if py.is_file():
            return py

    vdir = ROOT / ".venv"
    print(f"[1/2] A criar ambiente Python em {vdir} ...")
    venv.EnvBuilder(with_pip=True).create(str(vdir))
    py = _venv_python(vdir)
    print("[2/2] A instalar dependências (build/v8/requirements.txt) ...")
    subprocess.check_call([str(py), "-m", "pip", "install", "--upgrade", "pip", "-q"])
    subprocess.check_call([str(py), "-m", "pip", "install", "-r", str(ROOT / "build" / "v8" / "requirements.txt")])
    return py


def main() -> int:
    os.chdir(ROOT)
    py = _find_or_create_venv()

    chk = subprocess.run(
        [str(py), "-c", "import skia, numpy, PIL, glfw, sounddevice"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if chk.returncode != 0:
        print("A instalar dependências em falta (build/v8/requirements.txt) ...")
        subprocess.check_call([str(py), "-m", "pip", "install", "-r", str(ROOT / "build" / "v8" / "requirements.txt")])

    args = sys.argv[1:] if len(sys.argv) > 1 else ["--play"]
    return subprocess.call([str(py), "-u", str(ROOT / "build" / "v8" / "demo_v8.py"), *args])


if __name__ == "__main__":
    raise SystemExit(main())
