#!/usr/bin/env python3
"""Animático v0 — A Seta do Tempo.

Um comando:
    python3 build/render.py --config build/config.yaml

Gera 1080p25, 4:54, com a narração espeak-ng e som ambiente já normalizados.
Tudo é desenhado por código (PIL/NumPy); nenhuma imagem gerada por IA.
"""

import argparse
import math
import subprocess
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent


def rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def load_config(path):
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    v = cfg["video"]
    cfg["width"], cfg["height"] = v["width"], v["height"]
    cfg["fps"], cfg["duration"] = v["fps"], float(v["duration"])
    cfg["palette"] = {k: rgb(v2) for k, v2 in cfg["palette"].items()}
    return cfg


class Cache:
    def __init__(self, cfg):
        self.cfg = cfg
        self.p = cfg["palette"]
        self.w, self.h = cfg["width"], cfg["height"]
        self.over = 1.10
        self.images = {}
        self.texts = {}
        self.fonts = {}
        self.paper = self._paper()
        self.vignette = self._vignette()
        self.curve = self._curve()
        self.particles = self._particles()

    def font(self, size, kind="serif"):
        key = (size, kind)
        if key not in self.fonts:
            self.fonts[key] = ImageFont.truetype(self.cfg["fonts"][kind], size)
        return self.fonts[key]

    def _paper(self):
        rng = np.random.default_rng(7)
        base = np.array(self.p["paper"], dtype=np.float32)
        arr = np.empty((self.h, self.w, 3), dtype=np.float32)
        arr[:] = base
        arr += rng.normal(0, 2.6, (self.h, self.w, 1)).astype(np.float32)
        yy, xx = np.mgrid[0 : self.h, 0 : self.w]
        r = np.sqrt(((xx - self.w / 2) / (self.w / 2)) ** 2 + ((yy - self.h / 2) / (self.h / 2)) ** 2)
        shade = np.clip(1 - 0.13 * np.maximum(0, r - 0.35), 0.85, 1)[..., None]
        arr = np.clip(arr * shade, 0, 255).astype(np.uint8)
        return Image.fromarray(arr, "RGB")

    def _vignette(self):
        yy, xx = np.mgrid[0 : self.h, 0 : self.w]
        r = np.sqrt(((xx - self.w / 2) / (self.w / 2)) ** 2 + ((yy - self.h / 2) / (self.h / 2)) ** 2)
        a = np.clip((r - 0.55) * 115, 0, 55).astype(np.uint8)
        rgba = np.zeros((self.h, self.w, 4), dtype=np.uint8)
        rgba[:, :, :3] = np.array(self.p["sepia"], dtype=np.uint8)
        rgba[:, :, 3] = a
        return Image.fromarray(rgba, "RGBA")

    def _curve(self):
        pts = []
        for i in range(241):
            u = 2 * math.pi * i / 240
            x = 960 + 560 * (math.cos(u) + 0.28 * math.cos(2 * u)) / 1.28
            y = 570 - 300 * (math.sin(u) + 0.18 * math.sin(2 * u)) / 1.18
            pts.append((x, y))
        return pts

    def _particles(self):
        rng = np.random.default_rng(11)
        n = 130
        x0 = np.where(np.arange(n) < n // 2, rng.uniform(220, 800, n), rng.uniform(1120, 1700, n))
        y0 = rng.uniform(260, 800, n)
        x1 = rng.uniform(220, 1700, n)
        y1 = rng.uniform(260, 800, n)
        colors = np.where(np.arange(n) < n // 2, 0, 1)
        return x0, y0, x1, y1, colors

    def asset(self, filename):
        if filename in self.images:
            return self.images[filename]
        root = ROOT / self.cfg["assets"]["raw"]
        path = root / filename
        if not path.exists():
            path = ROOT / self.cfg["assets"]["derived"] / filename
        if path.name.startswith("sig_"):
            # Assinaturas mantêm a transparência; não são colorizadas.
            im = Image.open(path).convert("RGBA")
        else:
            # Paleta restrita: tudo passa a duotone sépia/marfim.
            gray = ImageOps.grayscale(Image.open(path).convert("RGB"))
            im = ImageOps.colorize(gray, black=(36, 28, 20), white=self.p["paper"], mid=self.p["sepia"])
        s = max(self.w * self.over / im.width, self.h * self.over / im.height)
        im = im.resize((max(self.w, int(im.width * s)), max(self.h, int(im.height * s))), Image.Resampling.LANCZOS)
        self.images[filename] = im
        return im

    def text(self, content, size, kind, color, max_width, italic=False):
        key = (content, size, kind, color, max_width, italic)
        if key in self.texts:
            return self.texts[key]
        font = self.font(size, "italic" if italic else kind)
        lines, cur = [], ""
        for block in content.split("\n"):
            for word in block.split(" "):
                token = word if not cur else cur + " " + word
                if font.getlength(token) <= max_width or not cur:
                    cur = token
                else:
                    lines.append(cur)
                    cur = word
            if cur:
                lines.append(cur)
                cur = ""
        lh = int(size * 1.32)
        layer = Image.new("RGBA", (max_width, lh * len(lines) + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for i, line in enumerate(lines):
            d.text((0, i * lh), line, font=font, fill=color + (255,))
        used = max(font.getlength(line) for line in lines)
        layer = layer.crop((0, 0, int(used) + 4, layer.height))
        self.texts[key] = layer
        return layer


def shot_at(shots, t):
    for s in shots:
        if s["start"] <= t < s["end"]:
            return s
    return shots[-1]


def compose(cache, shot, t, frame_no):
    w, h, p = cache.w, cache.h, cache.p
    kind = shot["kind"]
    local = (t - shot["start"]) / max(0.001, shot["end"] - shot["start"])
    img = cache.paper.copy().convert("RGBA")

    if kind in ("image", "facsimile"):
        asset = cache.asset(shot["asset"])
        if kind == "image":
            mx, my = asset.width - w, asset.height - h
            x = int(mx * min(1, local * 0.8))
            y = int(my * local * 0.35)
            img.paste(asset.crop((x, y, x + w, y + h)), (0, 0))
        else:
            # Fac-símile: dentro de um quadro, sem crop agressivo.
            tw, th = int(w * 0.80), int(h * 0.76)
            im = asset.copy()
            if shot.get("crop"):
                x0, y0, x1, y1 = shot["crop"]
                im = im.crop((int(x0 * im.width), int(y0 * im.height),
                              int(x1 * im.width), int(y1 * im.height)))
            im.thumbnail((tw, th), Image.Resampling.LANCZOS)
            box = Image.new("RGB", (im.width + 16, im.height + 16), p["sepia"])
            box.paste(im, (8, 8))
            img.paste(box, ((w - box.width) // 2, max(70, (h - box.height) // 2 - 60)))
        img = Image.alpha_composite(img, cache.vignette)

        # Assinatura / segunda imagem em pequeno incarto.
        for key, corner in (("signature", (w - 430, 80)), ("facsimile", (90, 80))):
            if shot.get(key):
                s = cache.asset(shot[key])
                s = s.copy()
                s.thumbnail((330, 220), Image.Resampling.LANCZOS)
                if s.mode == "RGBA":
                    img.alpha_composite(s, corner)
                else:
                    img.paste(s, corner)

    elif kind == "clock":
        asset = cache.asset(shot["asset"])
        mx, my = asset.width - w, asset.height - h
        img.paste(asset.crop((int(mx * local), int(my * local * 0.3), int(mx * local) + w, int(my * local * 0.3) + h)), (0, 0))
        img = Image.alpha_composite(img, cache.vignette)
        d = ImageDraw.Draw(img)
        cx, cy, r = w - 280, 250, 118
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=p["sepia"], width=5)
        for i in range(12):
            a = math.radians(-90 + i * 30)
            d.line((cx + 0.84 * r * math.cos(a), cy + 0.84 * r * math.sin(a),
                    cx + 0.95 * r * math.cos(a), cy + 0.95 * r * math.sin(a)), fill=p["sepia"], width=3)
        a = math.radians(-90 + 320 * local)
        d.line((cx, cy, cx + 0.74 * r * math.cos(a), cy + 0.74 * r * math.sin(a)), fill=p["accent"], width=7)

    elif kind == "bars":
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((310, 370, 1610, 500), radius=16, fill=p["accent"])
        d.rounded_rectangle((310, 620, 1610, 750), radius=16, fill=p["sepia"])
        d.text((360, 405), "quente", font=cache.font(58), fill=p["paper"])
        d.text((360, 655), "frio", font=cache.font(58), fill=p["paper"])
        d.line((960, 520, 960, 605), fill=p["ink"], width=4)

    elif kind == "curve":
        d = ImageDraw.Draw(img)
        pts = cache.curve
        d.line(pts, fill=p["sepia"], width=3)
        n = max(2, int(len(pts) * local))
        d.line(pts[:n], fill=p["accent"], width=8, joint="curve")
        d.ellipse((pts[n - 1][0] - 10, pts[n - 1][1] - 10, pts[n - 1][0] + 10, pts[n - 1][1] + 10), fill=p["accent"])

    elif kind == "particles":
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1, colors = cache.particles
        e = local * local * (3 - 2 * local)
        xs = x0 + (x1 - x0) * e
        ys = y0 + (y1 - y0) * e
        for x, y, c in zip(xs, ys, colors):
            col = p["accent"] if c == 0 else p["sepia"]
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)

    # Legendas
    d = ImageDraw.Draw(img)
    spec = bool(shot.get("spec", False))
    if shot.get("caption"):
        content = shot["caption"]
        if kind == "title":
            size, maxw, x, y = 66, int(w * 0.78), int(w * 0.11), int(h * 0.40)
        else:
            size, maxw, x, y = 46, int(w * 0.84), int(w * 0.08), h - 250
        layer = cache.text(content, size, "serif", p["ink"], maxw, italic=spec)
        d.rounded_rectangle((x - 24, y - 14, x + layer.width + 24, y + layer.height + 16),
                            radius=8, fill=p["paper"] + (215,))
        img.alpha_composite(layer, (x, y))
        if spec:
            dx, dy = x - 52, y + 24
            d.polygon(((dx, dy - 13), (dx + 13, dy), (dx, dy + 13), (dx - 13, dy)), fill=p["accent"])
    if shot.get("foot"):
        layer = cache.text(shot["foot"], 23, "small", p["sepia"], int(w * 0.86))
        d.rectangle((int(w * 0.07) - 12, h - 74, int(w * 0.07) + layer.width + 12, h - 18),
                    fill=p["paper"] + (200,))
        img.alpha_composite(layer, (int(w * 0.07), h - 62))
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--seconds", type=float, default=0, help="render curto para teste")
    ap.add_argument("--start", type=float, default=0, help="segundo inicial (para testar segmentos)")
    ap.add_argument("--no-audio", action="store_true")
    args = ap.parse_args()

    cfg = load_config(args.config)
    w, h, fps = cfg["width"], cfg["height"], cfg["fps"]
    duration = args.seconds or cfg["duration"]
    total = int(duration * fps)
    out = ROOT / cfg["video"]["output"]
    out.parent.mkdir(parents=True, exist_ok=True)

    if not args.no_audio:
        subprocess.run(["python3", str(ROOT / "build" / "make_audio.py")], check=True)

    cache = Cache(cfg)
    shots = cfg["shots"]
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
    ]
    if not args.no_audio:
        cmd += ["-i", str(ROOT / "build" / "audio" / "final.wav")]
    cmd += [
        "-c:v", "libx264", "-preset", cfg["video"]["preset"], "-crf", str(cfg["video"]["crf"]),
        "-pix_fmt", "yuv420p",
    ]
    if not args.no_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    first = int(args.start * fps)
    for f in range(first, first + total):
        t = f / fps
        frame = compose(cache, shot_at(shots, t), t, f)
        proc.stdin.write(frame.tobytes())
        if f % 1250 == 0:
            print(f"quadro {f}/{total} — {t:6.1f}s", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falhou")
    print("Render:", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
