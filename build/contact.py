#!/usr/bin/env python3
"""Folhas de contacto por segmentos de 30 s, para revisão do diretor.

Uso: python3 build/contact.py --video build/animatic_v0.mp4
Saída: build/review/segmento_00.jpg ... segmento_09.jpg
Cada folha tem 6 quadros (um de 5 em 5 s).
"""

import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = "/usr/share/fonts/TTF/DejaVuSerif.ttf"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="build/animatic_v0.mp4")
    ap.add_argument("--step", type=float, default=5.0)
    ap.add_argument("--span", type=float, default=30.0)
    args = ap.parse_args()

    video = ROOT / args.video
    out = ROOT / "build" / "review"
    out.mkdir(parents=True, exist_ok=True)
    nseg = int(294 // args.span) + 1

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        for s in range(nseg):
            t0 = s * args.span
            frames = []
            for k in range(6):
                t = t0 + k * args.step
                if t >= 294:
                    break
                p = tmpdir / f"s{s:02d}_k{k}.jpg"
                subprocess.run(
                    ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}",
                     "-i", str(video), "-frames:v", "1", "-q:v", "3", str(p)],
                    check=True,
                )
                frames.append((t, Image.open(p).convert("RGB").resize((480, 270))))
            if not frames:
                continue
            sheet = Image.new("RGB", (480 * 3, 300 * 2), (237, 227, 207))
            draw = ImageDraw.Draw(sheet)
            font = ImageFont.truetype(FONT, 20)
            for idx, (t, im) in enumerate(frames):
                x, y = (idx % 3) * 480, (idx // 3) * 300
                sheet.paste(im, (x, y + 24))
                draw.text((x + 8, y + 2), f"{int(t // 60):02d}:{int(t % 60):02d}", fill=(36, 28, 20), font=font)
            dest = out / f"segmento_{s:02d}.jpg"
            sheet.save(dest, quality=88)
            print(dest.relative_to(ROOT))


if __name__ == "__main__":
    main()
