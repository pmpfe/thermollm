#!/usr/bin/env python3
"""Compatibilidade: a geração de voz passou para build/audio.py (v0.4).

Este ficheiro existe apenas para que comandos antigos continuem a
funcionar. Já não gera áudio: delega em build/audio.py (variante espeak-ng),
que produz a narração, o ambiente, a mistura normalizada e
build/audio/timing.json com o deslocamento de 3 s do cartão de título.
Para a variante neural v0.5, usar build/voice_neural.py.

Uso:  python3 script/make_voice.py [--force] [--no-normalize]
      python3 build/audio.py       (equivalente, recomendado)
"""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "build" / "audio.py"


def main():
    args = [a for a in sys.argv[1:] if a != "--preview"]
    if len(args) != len(sys.argv[1:]):
        print("nota: --preview foi removido; build/audio.py gera sempre "
              "build/audio/final.wav", file=sys.stderr)
    print(f"make_voice.py → {TARGET.relative_to(ROOT)}", file=sys.stderr)
    sys.argv = [str(TARGET), *args]
    runpy.run_path(str(TARGET), run_name="__main__")


if __name__ == "__main__":
    main()
