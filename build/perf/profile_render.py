#!/usr/bin/env python3
"""Perfilagem curta da composição, sem gravar MP4.

Usa ``cProfile`` num trecho de poucos segundos (por omissão 5 s a partir de
t=3.0, que inclui o Plano 01 com Ken Burns e a transição para o Plano 02)
reproduzindo o caminho do ``render.py``: ``transition_at`` → ``compose`` →
``add_grain`` → ``add_spoken_subtitle``. Nenhum frame é escrito em disco.

Uso::

    build/perf/.venv/bin/python build/perf/profile_render.py --seconds 5 --top 5
"""

from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parent.parent
BUILD = ROOT / "build"
sys.path.insert(0, str(BUILD))

import render as R  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seconds", type=float, default=5.0,
                    help="duração do trecho a perfilar (por omissão 5 s)")
    ap.add_argument("--start", type=float, default=3.0,
                    help="tempo inicial em segundos (por omissão 3.0)")
    ap.add_argument("--timing", default="build/audio/timing_neural.json",
                    help="ficheiro de timing (relativo à raiz do projeto)")
    ap.add_argument("--top", type=int, default=5, help="funções a destacar")
    args = ap.parse_args()

    timing = Path(args.timing)
    if not timing.is_absolute():
        timing = ROOT / timing
    # A construção do Renderer (pré-cálculos) fica fora da medição.
    r = R.Renderer(timing)
    n = max(1, int(args.seconds * R.FPS))
    t0 = args.start

    def compor_trecho() -> None:
        """Compoe ``n`` quadros seguidos, descartando o resultado."""
        for i in range(n):
            t = t0 + i / R.FPS
            shot = R.shot_at(t)
            frame = R.transition_at(r, shot, t)
            if frame is None:
                frame = r.compose(shot, t)
            frame = r.add_grain(frame.convert("RGBA"), t)
            R.add_spoken_subtitle(r, frame, shot, t)

    # Aquecimento curto para popular os caches do renderizador.
    compor_trecho()

    perfil = cProfile.Profile()
    tic = time.perf_counter()
    perfil.enable()
    compor_trecho()
    perfil.disable()
    decorrido = time.perf_counter() - tic

    stats = pstats.Stats(perfil)
    print(f"Perfil: {n} quadros ({args.seconds:g} s) a partir de t={t0:g}; "
          f"trecho demo da entrega ({timing.name}).")
    print(f"Tempo total: {decorrido:.2f} s | média {decorrido / n * 1000:.1f} ms/quadro")
    print(f"\n--- Top {args.top} por tempo próprio (tottime) ---")
    stats.sort_stats("tottime").print_stats(args.top)
    print(f"\n--- Top {args.top} por tempo acumulado (cumtime) ---")
    stats.sort_stats("cumtime").print_stats(args.top)

    # Lista compacta para facilitar comparações entre execuções.
    buf = io.StringIO()
    pstats.Stats(perfil, stream=buf).sort_stats("tottime").print_stats(12)
    print("\n--- Resumo compacto (ms/quadro) ---")
    for linha in buf.getvalue().splitlines()[4:]:
        if not linha.strip():
            continue
        print(linha[:110])


if __name__ == "__main__":
    main()
