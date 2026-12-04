#!/usr/bin/env python3
"""Renderizador Skia GPU + SkSL para TermoLLM v7 («O Limite e a Seta»).

Uso:
  build/perf/.venv/bin/python build/v7/render_v7.py --stills 1.5,8.0,18.0,37.0
  build/perf/.venv/bin/python build/v7/render_v7.py --hw --mux
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import skia

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "build/perf"))
sys.path.insert(0, str(HERE))

from skia_gpu import SkiaTarget, image_info  # noqa: E402
from script_v7 import FPS, H, SCENES, TOTAL, W  # noqa: E402
from shaders_v7 import compile_shaders, simulate_gas_2d  # noqa: E402
from scenes_v7 import (  # noqa: E402
    ACCENT,
    INK,
    IVORY,
    OBSIDIAN,
    PAPER,
    AssetBank,
    SceneRenderer,
    TypeBank,
    draw_diamond,
    ease,
    skcol,
)


def scene_at(t: float) -> tuple[int, dict]:
    for i, s in enumerate(SCENES):
        if s["start"] <= t < s["end"]:
            return i, s
    return len(SCENES) - 1, SCENES[-1]


def load_lines(timing_path: Path) -> list[dict]:
    if not timing_path.exists():
        return []
    data = json.loads(timing_path.read_text(encoding="utf-8"))
    return data.get("lines", [])


def active_subtitle(lines: list[dict], t: float) -> tuple[dict | None, float]:
    best = None
    for r in lines:
        if r.get("no_sub"):
            continue
        a = r["start"] - 0.12
        b = r["end"] + 0.38
        if a <= t <= b:
            if best is None or r["start"] > best["start"]:
                best = r
    if best is None:
        return None, 0.0
    a_in = min(1.0, (t - (best["start"] - 0.12)) / 0.25)
    a_out = min(1.0, ((best["end"] + 0.38) - t) / 0.25)
    return best, max(0.0, min(a_in, a_out))


def draw_subtitle(canvas: skia.Canvas, tb: TypeBank, sub: dict,
                  alpha: float, dark_bg: bool) -> None:
    if alpha <= 0.01:
        return
    spec = bool(sub.get("spec"))
    kind = "sans_italic" if spec else "sans"
    size = 33.0
    lines = tb.wrap(sub["text"], kind, size, 1240.0)
    lh = size * 1.28
    max_w = max(tb.measure(ln, kind, size) for ln in lines)
    pad_x = 28.0
    left_extra = 24.0 if spec else 0.0
    box_w = max_w + pad_x * 2 + left_extra
    box_h = len(lines) * lh + 20.0
    bx = (W - box_w) * 0.5
    by = 975.0 - box_h

    # Fundo suave discreto para legibilidade impecável
    bg_col = (10, 12, 18) if dark_bg else (248, 244, 236)
    bg_alpha = (0.68 if dark_bg else 0.82) * alpha
    canvas.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by, box_w, box_h), 10, 10),
        skia.Paint(Color=skcol(bg_col, bg_alpha), AntiAlias=True),
    )
    fg = IVORY if dark_bg else INK
    tx = bx + pad_x + left_extra
    for i, ln in enumerate(lines):
        ty = by + 10.0 + size + i * lh - 2.0
        tb.draw_line(canvas, ln, tx, ty, kind, size, fg, alpha=alpha, shadow=dark_bg)
    if spec:
        draw_diamond(canvas, bx + pad_x + 7.0, by + 10.0 + size * 0.65, 5.5, ACCENT, alpha=alpha)


def make_sub_surface(target: SkiaTarget) -> skia.Surface:
    info = image_info(W, H)
    if target.context is not None and target.context.direct is not None:
        return skia.Surface.MakeRenderTarget(target.context.direct, skia.Budgeted.kNo, info)
    return skia.Surface.MakeRaster(info)


def compose_frame(target: SkiaTarget, sr: SceneRenderer, tb: TypeBank,
                  lines: list[dict], surf_a: skia.Surface, surf_b: skia.Surface,
                  t: float) -> None:
    idx, sc = scene_at(t)
    main_c = target.canvas
    local = t - sc["start"]
    trans = sc["trans"]
    tdur = sc["tdur"]

    if idx > 0 and trans != "cut" and tdur > 0 and local < tdur:
        prev_sc = SCENES[idx - 1]
        a = ease(local / tdur)
        ca = surf_a.getCanvas()
        cb = surf_b.getCanvas()
        ca.clear(skcol(OBSIDIAN))
        cb.clear(skcol(OBSIDIAN))
        dark_prev, foot_prev = sr.render_scene(ca, prev_sc, prev_sc["end"] - 0.01)
        dark_cur, foot_cur = sr.render_scene(cb, sc, t)
        img_a = surf_a.makeImageSnapshot()
        img_b = surf_b.makeImageSnapshot()

        main_c.clear(skcol(OBSIDIAN))
        samp = skia.SamplingOptions()
        if trans == "dissolve":
            main_c.drawImage(img_a, 0, 0, samp, skia.Paint(Alphaf=1.0 - a))
            main_c.drawImage(img_b, 0, 0, samp, skia.Paint(Alphaf=a))
        elif trans == "paper":
            main_c.drawImage(img_a, 0, 0, samp, skia.Paint(Alphaf=max(0.0, 1.0 - 2.0 * a)))
            if a < 0.5:
                main_c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=skcol(PAPER, a * 2.0)))
            else:
                main_c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=skcol(PAPER, (1.0 - a) * 2.0)))
                main_c.drawImage(img_b, 0, 0, samp, skia.Paint(Alphaf=(a - 0.5) * 2.0))
        elif trans == "wipe":
            main_c.drawImage(img_a, 0, 0)
            wx = a * W
            main_c.save()
            main_c.clipRect(skia.Rect.MakeXYWH(0, 0, wx, H))
            main_c.drawImage(img_b, 0, 0)
            main_c.restore()
        else:
            main_c.drawImage(img_b, 0, 0)

        dark_bg = dark_cur if a >= 0.5 else dark_prev
        foot = foot_cur if a >= 0.5 else foot_prev
        sr.footer(main_c, foot, dark_bg, alpha=1.0)
    else:
        main_c.clear(skcol(OBSIDIAN))
        dark_bg, foot = sr.render_scene(main_c, sc, t)
        sr.footer(main_c, foot, dark_bg, alpha=1.0)

    # Legenda falada sincronizada
    sub, sub_a = active_subtitle(lines, t)
    if sub is not None:
        draw_subtitle(main_c, tb, sub, sub_a, dark_bg)

    # Barra de progresso temporal ultra-subtil (2 px na base)
    prog_w = (t / TOTAL) * W
    main_c.drawRect(skia.Rect.MakeXYWH(0, H - 2, prog_w, 2),
                    skia.Paint(Color=skcol(ACCENT, 0.55)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", type=str, default="")
    ap.add_argument("--seconds", type=float, default=0.0)
    ap.add_argument("--hw", action="store_true", help="H.264 VAAPI hardware encode")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--preset", type=str, default="medium")
    ap.add_argument("--mux", action="store_true", help="Junta build/v7/audio/final.wav para deliver/v7/")
    ap.add_argument("--out", type=str, default="build/v7/video_silent.mp4")
    ap.add_argument("--final", type=str, default="deliver/v7/termollm_v7_1080p25.mp4")
    args = ap.parse_args()

    t_init = time.perf_counter()
    print("A carregar assets, fontes, shaders SkSL e simulação 2D...")
    assets = AssetBank()
    tb = TypeBank()
    lines = load_lines(HERE / "audio/timing.json")
    gas_sim = simulate_gas_2d(duration=16.0, fps=FPS, n_particles=240, seed=42)

    with SkiaTarget(W, H, prefer_gpu=True) as target:
        print(f"Skia backend: {target.backend} (init {time.perf_counter() - t_init:.2f}s)")
        shaders = compile_shaders()
        sr = SceneRenderer(assets, tb, shaders, gas_sim)
        surf_a = make_sub_surface(target)
        surf_b = make_sub_surface(target)

        if args.stills:
            outdir = HERE / "review/stills"
            outdir.mkdir(parents=True, exist_ok=True)
            from PIL import Image
            for tok in args.stills.split(","):
                t = float(tok)
                compose_frame(target, sr, tb, lines, surf_a, surf_b, t)
                rgba = target.snapshot()
                p = outdir / f"v7_t{t:06.1f}.jpg"
                Image.fromarray(rgba, "RGBA").convert("RGB").save(p, quality=92)
                print("still", p.relative_to(ROOT))
            return

        dur = args.seconds if args.seconds > 0 else TOTAL
        n_frames = int(round(dur * FPS))
        out_silent = ROOT / args.out
        out_silent.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
            "-r", str(FPS), "-i", "-",
        ]
        if args.hw:
            cmd += ["-vaapi_device", "/dev/dri/renderD128",
                    "-vf", "format=nv12,hwupload",
                    "-c:v", "h264_vaapi", "-qp", str(args.crf),
                    "-movflags", "+faststart"]
        else:
            cmd += ["-c:v", "libx264", "-preset", args.preset,
                    "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart"]
        cmd += [str(out_silent)]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.perf_counter()
        for f in range(n_frames):
            t = f / FPS
            compose_frame(target, sr, tb, lines, surf_a, surf_b, t)
            rgba = target.snapshot()
            proc.stdin.write(np.ascontiguousarray(rgba).tobytes())
            if f > 0 and f % 250 == 0:
                dt = time.perf_counter() - t0
                fps_real = f / dt
                eta = (n_frames - f) / max(0.1, fps_real)
                print(f"frame {f}/{n_frames} ({t:5.1f}s) · {fps_real:4.1f} fps · ETA {eta:4.0f}s", flush=True)

        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg falhou")
        elapsed = time.perf_counter() - t0
        print(f"Render silencioso concluído em {elapsed:.1f}s ({n_frames / elapsed:.1f} fps): {out_silent.relative_to(ROOT)}")

    if args.mux:
        audio_wav = HERE / "audio/final.wav"
        if not audio_wav.exists():
            raise FileNotFoundError(f"Áudio não encontrado: {audio_wav}")
        out_final = ROOT / args.final
        out_final.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(out_silent), "-i", str(audio_wav),
            "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart", str(out_final),
        ], check=True)
        print(f"Entrega final: {out_final.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
