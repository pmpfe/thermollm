#!/usr/bin/env python3
"""Micro-benchmarks: PIL/NumPy (render.py) vs Skia CPU vs Skia GPU.

Compara as operações que dominam a composição do animatic:
  * cover + zoom de imagem 1920x1080 (o "Ken Burns" de ``Cover.frame``);
  * desenho de texto com SpaceGrotesk e Inter;
  * rectângulos arredondados com alpha blend;
  * legenda com wrapping (``render.text_layer``);
  * grão (``Renderer.add_grain``).

O ``render.py`` é apenas importado (sem alterações e sem chamar ``main()``)
para extrair a baseline real das funções usadas pelo renderizador.

Uso::

    build/perf/.venv/bin/python build/perf/bench_skia.py --reps 20

A coluna ``GPU+read`` inclui ``makeImageSnapshot().toarray()`` — é esse o
número relevante para decidir integração, porque o encoder precisa do RGBA.
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parent.parent
BUILD = ROOT / "build"
sys.path.insert(0, str(BUILD))
sys.path.insert(0, str(AQUI))

import render as R  # noqa: E402  (import de leitura; main() não é chamado)
import skia  # noqa: E402
from skia_gpu import gpu_canvas  # noqa: E402

W, H = R.W, R.H

# ── fixtures (criados uma vez, fora da medição) ────────────────────────────
ASSET = "clausius.jpg"
SRC_PIL = R.duotone_cached(ASSET).convert("RGBA")   # dimensão original do asset
COVER = R.Cover(SRC_PIL, W, H)  # como em Renderer.cover: cache entre quadros
# O equivalente Skia parte do mesmo "big" (já em 16:9) para que o crop seja idêntico.
BIG_W, BIG_H = COVER.big.size
_SRC_BIG = COVER.big
# Os buffers têm de permanecer vivos enquanto o Pixmap existir: o skia não
# copia a memória no construtor do Pixmap (MakeRasterCopy é que copia).
_SRC_BUF = np.asarray(_SRC_BIG).tobytes()
_PIX = skia.Pixmap(
    skia.ImageInfo.Make(BIG_W, BIG_H, skia.kRGBA_8888_ColorType,
                        skia.kPremul_AlphaType, skia.ColorSpace.MakeSRGB()),
    _SRC_BUF, BIG_W * 4)
SRC_SKIA = skia.Image.MakeRasterCopy(_PIX)

_TILE = R.make_grain(512, seed=3)
_GRAIN_BIG = Image.new("RGBA", (W + 512, H + 512))
for _y in range(0, _GRAIN_BIG.height, 512):
    for _x in range(0, _GRAIN_BIG.width, 512):
        _GRAIN_BIG.paste(_TILE, (_x, _y))
_GRAIN_BUF = np.asarray(_TILE).tobytes()
_GRAIN_SKIA = skia.Image.MakeRasterCopy(skia.Pixmap(
    skia.ImageInfo.Make(512, 512, skia.kRGBA_8888_ColorType,
                        skia.kPremul_AlphaType, skia.ColorSpace.MakeSRGB()),
    _GRAIN_BUF, 512 * 4))

_TIPOS: dict[tuple[str, int], object] = {}


def tipo(path: Path, size: int):
    """Typeface Skia cacheado por ficheiro e tamanho."""
    key = (str(path), size)
    if key not in _TIPOS:
        _TIPOS[key] = skia.Font(skia.Typeface.MakeFromFile(str(path), 0), size)
    return _TIPOS[key]


DISPLAY = "A SETA DO TEMPO"
SANS = "Do zero absoluto a seta do tempo: uma historia da termodinamica."
CAPTION = ("Uma maquina de Carnot nao pode ser mais eficiente que outra "
           "a operar entre as mesmas temperaturas.")


def novo_frame():
    """Frame RGBA novo por iteração, como em ``Renderer.paper_frame``."""
    return Image.new("RGBA", (W, H), (*R.PAPER, 255))


# ── 1. cover + zoom ────────────────────────────────────────────────────────
def pil_cover_zoom():
    """``Cover.frame`` real: crop do big map (1.22x) + resize bilinear."""
    COVER.frame(1.12, 0.5, 0.5)


def skia_cover_zoom(alvo):
    """Mesmo crop de ``Cover.frame`` num único ``drawImageRect`` bilinear."""
    z = 1.12
    cw, ch = int(BIG_W / z), int(BIG_H / z)
    cx, cy = int(0.5 * BIG_W), int(0.5 * BIG_H)
    x = min(max(0, cx - cw // 2), BIG_W - cw)
    y = min(max(0, cy - ch // 2), BIG_H - ch)
    alvo.canvas.drawImageRect(
        SRC_SKIA,
        skia.Rect.MakeXYWH(x, y, cw, ch),
        skia.Rect.MakeWH(W, H),
        skia.SamplingOptions(skia.FilterMode.kLinear))
    alvo.flush()


# ── 2. texto ───────────────────────────────────────────────────────────────
def pil_texto(texto, size, kind, tracking):
    """Desenho com ``draw_tracked`` do render.py, numa camada nova."""
    lay = Image.new("RGBA", (1600, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    R.draw_tracked(d, (10, 10), texto, R.font(size, kind), R.INK, tracking)


def skia_texto(alvo, texto, size, path, tracking):
    """TextBlob单个 run; tracking aproximado por blocos por carácter."""
    f = tipo(path, size)
    paint = skia.Paint(Color=skia.Color(*R.INK))
    c = alvo.canvas
    if tracking:
        x = 10.0
        for ch in texto:
            blob = skia.TextBlob.MakeFromString(ch, f)
            c.drawTextBlob(blob, x, 10 + size, paint)
            x += f.measureText(ch) + tracking
    else:
        blob = skia.TextBlob.MakeFromString(texto, f)
        c.drawTextBlob(blob, 10, 10 + size, paint)
    alvo.flush()


def pil_display():
    pil_texto(DISPLAY, 64, "display", 1)


def skia_display(alvo):
    skia_texto(alvo, DISPLAY, 64, R.FONTS["display"], 1)


def pil_sans():
    pil_texto(SANS, 26, "sans", 1)


def skia_sans(alvo):
    skia_texto(alvo, SANS, 26, R.FONTS["sans"], 1)


# ── 3. rectângulos arredondados + alpha blend ──────────────────────────────
def pil_rounded():
    frame = novo_frame()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(20):
        x = 120 + (i % 5) * 340
        y = 160 + (i // 5) * 190
        d.rounded_rectangle((x, y, x + 280, y + 120), radius=18,
                            fill=(*R.ACCENT, 90))
    Image.alpha_composite(frame, lay)


def skia_rounded(alvo):
    c = alvo.canvas
    c.clear(skia.Color(*R.PAPER))
    paint = skia.Paint(Color=skia.Color4f(R.ACCENT[0] / 255, R.ACCENT[1] / 255,
                                          R.ACCENT[2] / 255, 90 / 255))
    for i in range(20):
        x = 120 + (i % 5) * 340
        y = 160 + (i // 5) * 190
        c.drawRRect(skia.RRect.MakeRectXY(
            skia.Rect.MakeXYWH(x, y, 280, 120), 18, 18), paint)
    alvo.flush()


# ── 4. legenda com wrapping ────────────────────────────────────────────────
def pil_caption():
    frame = novo_frame()
    # __wrapped__ evita o lru_cache: queremos o custo real do wrapping+desenho.
    lay = R.text_layer.__wrapped__(CAPTION, 31, "sans", R.INK, 720,
                                   "left", 1.22, 1, False, None)
    frame.alpha_composite(lay, (120, 700))


def skia_caption(alvo):
    f = tipo(R.FONTS["sans"], 31)
    tracking, max_width, lh = 1, 720.0, int(31 * 1.22)
    linhas, cur = [], ""
    for word in CAPTION.split(" "):
        tok = f"{cur} {word}" if cur else word
        if f.measureText(tok) + tracking * len(tok) <= max_width or not cur:
            cur = tok
        else:
            linhas.append(cur)
            cur = word
    if cur:
        linhas.append(cur)
    c = alvo.canvas
    c.clear(skia.Color(*R.PAPER))
    paint = skia.Paint(Color=skia.Color(*R.INK))
    for i, linha in enumerate(linhas):
        x = 120.0
        for ch in linha:
            blob = skia.TextBlob.MakeFromString(ch, f)
            c.drawTextBlob(blob, x, 700 + i * lh + 31, paint)
            x += f.measureText(ch) + tracking
    alvo.flush()


# ── 5. grão ────────────────────────────────────────────────────────────────
def pil_grain():
    frame = novo_frame()
    ox, oy = int(1.0 * 2.0) % 512, int(1.0 * 1.3) % 512
    layer = _GRAIN_BIG.crop((ox, oy, ox + W, oy + H))
    Image.alpha_composite(frame, layer)


def skia_grain(alvo):
    c = alvo.canvas
    c.clear(skia.Color(*R.PAPER))
    for y in range(0, H, 512):
        for x in range(0, W, 512):
            c.drawImage(_GRAIN_SKIA, x, y)
    alvo.flush()


CASOS = [
    ("cover+zoom 1920x1080", pil_cover_zoom, skia_cover_zoom),
    ("texto display (64px)", pil_display, skia_display),
    ("texto sans (26px)", pil_sans, skia_sans),
    ("20 rects arredondados", pil_rounded, skia_rounded),
    ("legenda com wrapping", pil_caption, skia_caption),
    ("grao full-frame", pil_grain, skia_grain),
]


def medir(fn, reps: int, warmup: int) -> float:
    """Mediana do tempo em ms/op após aquecimento."""
    for _ in range(warmup):
        fn()
    tempos = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        tempos.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(tempos)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reps", type=int, default=20, help="iterações por caso")
    ap.add_argument("--warmup", type=int, default=5, help="iterações de aquecimento")
    ap.add_argument("--no-gpu", action="store_true", help="forçar apenas CPU")
    args = ap.parse_args()

    print(f"skia {getattr(skia, '__version__', '?')} | PIL {Image.__version__} "
          f"| numpy {np.__version__} | {args.reps} reps, {args.warmup} warmup")
    with gpu_canvas(W, H, prefer_gpu=False) as cpu:
        resultados = []
        with gpu_canvas(W, H, prefer_gpu=not args.no_gpu) as gpu:
            tem_gpu = gpu.backend == "gpu-egl"
            print("backend GPU:", "EGL/OpenGL" if tem_gpu else "indisponível (CPU)")
            for nome, fpil, fskia in CASOS:
                t_pil = medir(fpil, args.reps, args.warmup)
                t_cpu = medir(lambda: fskia(cpu), args.reps, args.warmup)
                t_cpu_full = medir(lambda: (fskia(cpu), cpu.snapshot()),
                                   args.reps, args.warmup)
                if tem_gpu:
                    t_gpu = medir(lambda: fskia(gpu), args.reps, args.warmup)
                    t_gpu_full = medir(lambda: (fskia(gpu), gpu.snapshot()),
                                       args.reps, args.warmup)
                else:
                    t_gpu = t_gpu_full = float("nan")
                resultados.append((nome, t_pil, t_cpu, t_cpu_full, t_gpu, t_gpu_full))

        hdr = (f"{'operação':<24} {'PIL/NP':>9} {'SkCPU':>9} {'CPU+read':>9} "
               f"{'GPU(subm)':>10} {'GPU+read':>9} {'xCPU':>6} {'xGPU+read':>9}")
        print("\n" + hdr)
        print("-" * len(hdr))
        for nome, tp, tc, tcf, tg, tgf in resultados:
            print(f"{nome:<24} {tp:8.2f}ms {tc:8.2f}ms {tcf:8.2f}ms "
                  f"{tg:9.2f}ms {tgf:8.2f}ms {tp/tc:5.2f}x {tp/tgf:8.2f}x")

        # custo isolado do readback (sem desenho nova)
        with gpu_canvas(W, H, prefer_gpu=False) as cpu2:
            r_cpu = medir(lambda: cpu2.snapshot(), args.reps, args.warmup)
        if tem_gpu:
            with gpu_canvas(W, H, prefer_gpu=True) as gpu2:
                r_gpu = medir(lambda: gpu2.snapshot(), args.reps, args.warmup)
        else:
            r_gpu = float("nan")
        frame_pil = novo_frame()
        r_pil = medir(lambda: np.asarray(frame_pil), args.reps, args.warmup)
        r_enc = medir(lambda: frame_pil.convert("RGB").tobytes(),
                      args.reps, args.warmup)
        print(f"\nreadback 1920x1080 RGBA: Skia CPU {r_cpu:.2f} ms | "
              f"Skia GPU {r_gpu:.2f} ms | PIL np.asarray {r_pil:.2f} ms")
        print(f"caminho de encode actual (PIL convert RGB + tobytes): "
              f"{r_enc:.2f} ms/quadro")
        print("Nota: ms/op (mediana). GPU(subm) mede só a submissão assíncrona; "
              "GPU+read força a conclusão e inclui o readback para o encoder.")


if __name__ == "__main__":
    main()
