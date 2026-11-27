#!/usr/bin/env python3
"""A Seta do Tempo — renderizador 0.4.

Um comando:
    python3 build/render.py

Saída: build/animatic_v04.mp4 (1920×1080, 25 fps, ~4:58) e, com áudio,
build/audio/final.wav.  Tudo é desenhado por código (PIL/NumPy) a partir
de assets de domínio público / CC; nenhuma imagem gerada por IA.
"""

import argparse
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
from timeline import (OFFSET, TOTAL, SHOTS, SCENES, NO_SUB,  # noqa: E402
                      SPEC_LINES)

# ── paleta ─────────────────────────────────────────────────────────────────
PAPER = (237, 227, 207)
IVORY = (247, 240, 226)
SEPIA = (107, 74, 47)
INK = (36, 28, 20)
ACCENT = (156, 59, 46)
COOL = (92, 84, 78)
STONE = (58, 45, 35)

W, H, FPS = 1920, 1080, 25

# A legenda assenta entre y=934 e y=1000; o rodapé começa em y=1032.
# Tudo o que é imagem ou assinatura deve terminar acima de SUB_CLEAR.
SUB_BASE = 1000
SUB_CLEAR = 14
FOOT_Y = 1032


def rgb(t):
    return tuple(int(t[i:i + 2], 16) for i in (1, 3, 5))


# ── fontes ─────────────────────────────────────────────────────────────────
FONTS = {
    "serif": ROOT / "build/fonts/EBGaramond.ttf",
    "italic": ROOT / "build/fonts/EBGaramond-Italic.ttf",
    "sans": ROOT / "build/fonts/Inter.ttf",
    "sans_italic": ROOT / "build/fonts/Inter-Italic.ttf",
}
_font_cache = {}


def font(size, kind="serif", weight=None):
    key = (size, kind, weight)
    if key not in _font_cache:
        f = ImageFont.truetype(str(FONTS[kind]), size)
        if weight:
            try:
                names = [n.decode() if isinstance(n, bytes) else n
                         for n in f.get_variation_names()]
                if weight in names:
                    f.set_variation_by_name(weight)
            except Exception:
                pass
        _font_cache[key] = f
    return _font_cache[key]


def measure(text, f, tracking=0):
    if not text:
        return 0.0
    return sum(f.getlength(ch) for ch in text) + tracking * (len(text) - 1)


def block_width(text, size, kind="serif", weight=None):
    f = font(size, kind, weight)
    return max(measure(line, f) for line in text.split("\n"))


def draw_tracked(d, xy, text, f, color, tracking=0):
    x, y = xy
    fill = color + (255,) if len(color) == 3 else color
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + tracking


@lru_cache(maxsize=768)
def text_layer(text, size, kind="serif", color=INK, max_width=1400,
               align="left", line_height=1.22, tracking=0,
               uppercase=False, weight=None):
    f = font(size, kind, weight)
    if uppercase:
        text = text.upper()
    lines = []
    for block in text.split("\n"):
        cur = ""
        for word in block.split(" "):
            token = (cur + " " + word) if cur else word
            if measure(token, f, tracking) <= max_width or not cur:
                cur = token
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    widths = [measure(l, f, tracking) for l in lines]
    lw = int(max(widths)) + 4 if align == "left" else int(max_width)
    lh = int(size * line_height)
    layer = Image.new("RGBA", (max(4, lw), lh * len(lines) + int(size * 0.35)),
                      (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i, line in enumerate(lines):
        x = 0 if align == "left" else (lw - widths[i]) / 2
        draw_tracked(d, (x, i * lh), line, f, color, tracking)
    return layer


def diamond(d, cx, cy, r, color=ACCENT):
    d.polygon(((cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)),
              fill=color)


def paste_soft(frame, lay, x, y, alpha=1.0):
    """Cola uma camada com opacidade animada, sem criar cópias desnecessárias."""
    x, y = int(x), int(y)
    if alpha >= 0.999:
        frame.alpha_composite(lay, (x, y))
        return
    a = max(0.0, min(1.0, alpha))
    lay = lay.copy()
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    frame.alpha_composite(lay, (x, y))


def figure_mark(frame, x, y, text, alpha=1.0, color=SEPIA, size=16):
    """Numeração discreta de estampa/fac-símile, no estilo de atlas."""
    d = ImageDraw.Draw(frame)
    lay = text_layer(text, size, "sans", color, 240, tracking=3,
                     uppercase=True, weight="Medium")
    paste_soft(frame, lay, x, y, alpha)
    a = max(0, min(1, alpha))
    d.line((x, y + lay.height + 7, x + min(84, lay.width), y + lay.height + 7),
           fill=color + (int(105 * a),), width=1)


def rule(d, x0, y, x1, alpha=1.0, color=SEPIA, width=1):
    d.line((x0, y, x1, y), fill=color + (int(70 * max(0, min(1, alpha))),),
           width=width)


# ── papel, grão, luz ───────────────────────────────────────────────────────
def make_paper(w, h, seed=7):
    rng = np.random.default_rng(seed)
    small = rng.normal(0, 1, (max(2, h // 7), max(2, w // 7))).astype(np.float32)
    small = (small - small.min()) / (np.ptp(small) + 1e-6)
    mot = np.array(Image.fromarray((small * 255).astype(np.uint8))
                   .resize((w, h), Image.BICUBIC), dtype=np.float32) / 255 - 0.5
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    arr = np.array(PAPER, dtype=np.float32)[None, None, :] + (mot * 9 + fine * 2.1)[..., None]
    yy, xx = np.mgrid[0:h, 0:w]
    light = 1.0 + 0.030 * (1 - (xx / w * 0.65 + yy / h * 0.35))
    arr *= light[..., None]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    arr *= np.clip(1 - 0.11 * np.maximum(0, r - 0.45), 0.84, 1)[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def make_vignette(w, h, strength=42):
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip((r - 0.52) * (strength * 2.4), 0, strength).astype(np.uint8)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = INK
    rgba[..., 3] = a
    return Image.fromarray(rgba, "RGBA")


def make_grain(size=512, seed=3):
    rng = np.random.default_rng(seed)
    v = rng.integers(0, 2, (size, size))
    a = rng.integers(0, 9, (size, size))
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., 0] = np.where(v, 255, 0)
    rgba[..., 1] = rgba[..., 0]
    rgba[..., 2] = rgba[..., 0]
    rgba[..., 3] = a
    return Image.fromarray(rgba, "RGBA")


def make_light(w, h):
    g = np.linspace(0, 1, w * 2, dtype=np.float32)
    band = np.exp(-((g - 0.5) / 0.16) ** 2)
    arr = np.tile(band[None, :], (h, 1))
    rgba = np.zeros((h, w * 2, 4), dtype=np.uint8)
    rgba[..., 0] = 255
    rgba[..., 1] = 248
    rgba[..., 2] = 232
    rgba[..., 3] = (arr * 20).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


# ── imagem ─────────────────────────────────────────────────────────────────
def load_asset(name):
    if name.startswith(("derived/", "raw/")):
        p = ROOT / "assets" / name
    else:
        p = ROOT / "assets" / "raw" / name
        if not p.exists():
            p = ROOT / "assets" / "derived" / name
    return Image.open(p)


def duotone(name, crop=None, contrast=1.0, cool=False):
    im = load_asset(name).convert("RGB")
    if crop:
        x0, y0, x1, y1 = crop
        im = im.crop((int(x0 * im.width), int(y0 * im.height),
                      int(x1 * im.width), int(y1 * im.height)))
    g = ImageOps.grayscale(im)
    g = ImageOps.autocontrast(g, cutoff=0.4)
    g = ImageEnhance.Contrast(g).enhance(contrast)
    if cool:
        return ImageOps.colorize(g, black=(24, 28, 32), white=(236, 239, 240),
                                 mid=(78, 92, 104))
    return ImageOps.colorize(g, black=INK, white=IVORY, mid=SEPIA)


def texture_multiply(im, strength=0.22, seed=11):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 5.0, (im.height, im.width)).astype(np.float32) + 247
    tex = Image.fromarray(np.clip(n, 0, 255).astype(np.uint8), "L").convert("RGB")
    return Image.blend(im, ImageChops.multiply(im, tex), strength)


class Cover:
    def __init__(self, im, w, h, max_zoom=1.22):
        self.w, self.h, self.mz = w, h, max_zoom
        self.big = im.resize((int(w * max_zoom), int(h * max_zoom)),
                             Image.Resampling.LANCZOS)

    def frame(self, z, fx, fy):
        z = max(1.0, min(self.mz, z))
        cw = int(self.big.width / z)
        ch = int(self.big.height / z)
        cx = int(fx * self.big.width)
        cy = int(fy * self.big.height)
        x0 = min(max(0, cx - cw // 2), self.big.width - cw)
        y0 = min(max(0, cy - ch // 2), self.big.height - ch)
        return self.big.crop((x0, y0, x0 + cw, y0 + ch)).resize(
            (self.w, self.h), Image.Resampling.BILINEAR)


def eased(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def motion_at(m, u):
    e = eased(u)
    z = m["z0"] + (m["z1"] - m["z0"]) * e
    fx = m["fx0"] + (m["fx1"] - m["fx0"]) * e
    fy = m["fy0"] + (m["fy1"] - m["fy0"]) * e
    return z, fx, fy


# ── placas, etiquetas ──────────────────────────────────────────────────────
def plate_image(name, crop=None, height=None, width=None, border=2,
                contrast=1.0, cool=False):
    im = duotone(name, crop, contrast, cool)
    if height:
        s = height / im.height
        im = im.resize((max(1, int(im.width * s)), height), Image.Resampling.LANCZOS)
    elif width:
        s = width / im.width
        im = im.resize((width, max(1, int(im.height * s))), Image.Resampling.LANCZOS)
    im = texture_multiply(im)
    if border:
        b = Image.new("RGB", (im.width + 2 * border, im.height + 2 * border), SEPIA)
        b.paste(im, (border, border))
        im = b
    return im


_shadow_cache = {}


def plate_shadow(w, h, blur=16, alpha=92, dx=8, dy=12):
    key = (w, h, blur, alpha, dx, dy)
    if key not in _shadow_cache:
        pad = blur * 3
        layer = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rectangle((pad + dx, pad + dy, pad + dx + w, pad + dy + h),
                    fill=(20, 14, 10, alpha))
        _shadow_cache[key] = (layer.filter(ImageFilter.GaussianBlur(blur)), pad)
    return _shadow_cache[key]


def paste_plate(frame, plate, x, y, shadow=True):
    if shadow:
        sh, pad = plate_shadow(plate.width, plate.height)
        frame.alpha_composite(sh, (x - pad, y - pad))
    frame.alpha_composite(plate.convert("RGBA"), (x, y))


def label_block(label, max_width=720, name_size=48, mode="dark"):
    light = mode == "light"
    c_kick = IVORY if light else SEPIA
    c_name = IVORY if light else INK
    c_dates = (226, 214, 194) if light else SEPIA
    c_note = (244, 236, 220) if light else INK
    c_rule = (238, 220, 192) if light else ACCENT
    kicker = label.get("kicker", "")
    name = label.get("name", "")
    dates = label.get("dates", "")
    note = label.get("note", "")
    spec = label.get("spec", False)
    parts = []
    if kicker:
        parts.append(("kicker", text_layer(kicker, 18, "sans", c_kick,
                                           max_width, tracking=4, uppercase=True,
                                           weight="Medium")))
    if name:
        size = name_size
        while size > 32 and measure(name, font(size, "serif", "Medium")) > max_width:
            size -= 2
        parts.append(("name", text_layer(name, size, "serif", c_name,
                                         max_width, weight="Medium")))
    if dates:
        parts.append(("dates", text_layer(dates, 22, "sans", c_dates,
                                          max_width, tracking=1)))
    if note:
        parts.append(("note", text_layer(note, 27, "italic",
                                         c_note if spec else
                                         ((230, 219, 200) if light else SEPIA),
                                         max_width, line_height=1.28)))
    gap = 10
    total_h = sum(p[1].height for p in parts) + gap * (len(parts) + 1)
    width = max(p[1].width for p in parts) if parts else 10
    layer = Image.new("RGBA", (int(width) + 40, total_h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = 4
    d.line((0, y, 44, y), fill=c_rule + (255,), width=2)
    y += 12
    for kind, part in parts:
        if kind == "note" and spec:
            diamond(d, 7, y + part.height // 2 - 4, 7,
                    color=c_rule)
            layer.alpha_composite(part, (24, y))
        else:
            layer.alpha_composite(part, (0, y))
        y += part.height + gap
    if not light:
        return layer
    # Sombra suave: as etiquetas de planos cheios ficam sobre fotografia.
    pad = 14
    out = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad),
                    (0, 0, 0, 0))
    a = layer.getchannel("A").point(lambda v: int(v * 0.80))
    shadow = Image.new("RGBA", layer.size, INK + (0,))
    shadow.putalpha(a)
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    out.alpha_composite(shadow, (pad + 2, pad + 3))
    out.alpha_composite(layer, (pad, pad))
    return out


def caption_layer(text, size=21, color=SEPIA, tracking=1, italic=False):
    return text_layer(text, size, "italic" if italic else "sans", color,
                      1200, tracking=tracking)


def paste_footer(frame, text, mode="dark", max_width=1500):
    if not text:
        return
    color = IVORY if mode == "light" else SEPIA
    alpha = 190 if mode == "light" else 165
    layer = text_layer(text, 16, "sans", color, max_width, tracking=1.5).copy()
    if mode == "light":
        # halo suave para ler sobre imagens
        halo = layer.copy()
        a = halo.getchannel("A").point(lambda v: int(v * 0.55))
        halo.putalpha(a)
        halo = halo.filter(ImageFilter.GaussianBlur(5))
        frame.alpha_composite(halo, (108, FOOT_Y))
    a = layer.getchannel("A").point(lambda v: int(v * alpha / 255))
    layer.putalpha(a)
    frame.alpha_composite(layer, (108, FOOT_Y))


def paste_running_head(frame, t, mode="dark"):
    scene = SCENES[0]
    for s in SCENES:
        if t >= s[0]:
            scene = s
    start, numeral, name = scene
    color = IVORY if mode == "light" else SEPIA
    base_alpha = 0.34 if mode == "light" else 0.42
    age = t - start
    a = base_alpha + (0.5 * max(0.0, 1 - age / 2.8))
    a = min(0.8, a)
    left = text_layer("A SETA DO TEMPO", 13, "sans", color, 500,
                      tracking=5, uppercase=True, weight="Medium")
    right_text = (numeral + " · " + name) if numeral else name
    right = text_layer(right_text, 13, "sans", color, 700,
                       tracking=4, uppercase=True, weight="Medium")
    for lay, x in ((left, 108), (right, W - 108 - right.width)):
        la = lay.getchannel("A").point(lambda v: int(v * a))
        lay = lay.copy()
        lay.putalpha(la)
        if mode == "light":
            sh = Image.new("RGBA", lay.size, INK + (0,))
            sh.putalpha(la.point(lambda v: int(v * 0.75)))
            sh = sh.filter(ImageFilter.GaussianBlur(5))
            frame.alpha_composite(sh, (x, 54))
        frame.alpha_composite(lay, (x, 54))


def scene_of(t):
    cur = SCENES[0]
    for s in SCENES:
        if t >= s[0]:
            cur = s
    return cur


def engrave_page(frame, t=0.0, side=None, watermark=False, reveal=1.0):
    """Moldura de gravura e regras de margem: enche o espaço vazio com
    estrutura tipográfica, sem acrescentar informação nova.

    `reveal` desenha os filetes a partir do canto superior esquerdo, em
    sensos horário; é usado para que a moldura se instale suavemente no
    início de cada plano, em vez de aparecer de repente.
    """
    e = eased(reveal)
    if e <= 0:
        return frame
    d = ImageDraw.Draw(frame)
    x0, y0, x1, y1 = 92, 92, W - 92, H - 92
    dw, dh = x1 - x0, y1 - y0
    d.line((x0, y0, x0 + dw * e, y0), fill=SEPIA + (int(30 * e),), width=1)
    d.line((x1, y0, x1, y0 + dh * e), fill=SEPIA + (int(30 * e),), width=1)
    d.line((x1, y1, x1 - dw * e, y1), fill=SEPIA + (int(30 * e),), width=1)
    d.line((x0, y1, x0, y1 - dh * e), fill=SEPIA + (int(30 * e),), width=1)
    for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1),
                         (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((x, y, x + 38 * sx * e, y), fill=SEPIA + (int(68 * e),), width=2)
        d.line((x, y, x, y + 38 * sy * e), fill=SEPIA + (int(68 * e),), width=2)
    if side in ("left", "right"):
        # A régua fica junto à margem (x=104), nunca sobre as etiquetas
        # dos planos plate-right, que começam em x=130.
        x = 104 if side == "left" else W - 104
        d.line((x, 180, x, 180 + 710 * e), fill=SEPIA + (int(24 * e),), width=1)
        diamond(d, x, 180, 5, SEPIA + (int(70 * e),))
        if e > 0.97:
            diamond(d, x, 890, 5, SEPIA + (int(70 * e),))
    if watermark:
        _, numeral, _ = scene_of(t)
        if numeral:
            lay = text_layer(numeral, 240, "serif", SEPIA, 460,
                             align="center", weight="Light")
            paste_soft(frame, lay, (150 if side == "left" else W - 620), 640,
                       0.035 * e)
    return frame


# ── legendas ───────────────────────────────────────────────────────────────
def subtitle_layer(text, mode, spec=False):
    color = IVORY if mode == "light" else INK
    halo = INK if mode == "light" else IVORY
    f = font(37, "italic" if spec else "serif")
    maxw = 1240
    lines = []
    cur = ""
    for word in text.split(" "):
        token = (cur + " " + word) if cur else word
        if f.getlength(token) <= maxw or not cur:
            cur = token
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    lh = int(37 * 1.24)
    left = 30 if spec else 0
    lw = int(max(f.getlength(l) for l in lines)) + 40 + left
    lh_total = lh * len(lines) + 20
    txt = Image.new("RGBA", (lw, lh_total), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    for i, line in enumerate(lines):
        x = left + (lw - left - f.getlength(line)) / 2
        d.text((x, 10 + i * lh), line, font=f, fill=color + (255,))
    if spec:
        diamond(d, 10, 10 + lh // 2 - 4, 6)
    halo_l = Image.new("RGBA", (lw, lh_total), (0, 0, 0, 0))
    dh = ImageDraw.Draw(halo_l)
    for i, line in enumerate(lines):
        x = left + (lw - left - f.getlength(line)) / 2
        dh.text((x, 10 + i * lh), line, font=f, fill=halo + (255,))
    halo_l = halo_l.filter(ImageFilter.GaussianBlur(7))
    out = Image.new("RGBA", (lw, lh_total), (0, 0, 0, 0))
    out.alpha_composite(halo_l)
    out.alpha_composite(txt)
    return out


# ── elementos programáticos ────────────────────────────────────────────────
def draw_bars(frame, t, local, dur):
    d = ImageDraw.Draw(frame)
    x0, x1 = 250, 1670
    # quente
    d.rectangle((x0, 300, x1, 470), fill=ACCENT + (255,))
    # frio
    d.rectangle((x0, 620, x1, 790), fill=SEPIA + (255,))
    for y, lab, col in ((300, "QUENTE", IVORY), (620, "FRIO", IVORY)):
        lay = text_layer(lab, 22, "sans", col, 400, tracking=5, uppercase=True,
                         weight="Medium")
        frame.alpha_composite(lay, (x0 + 34, y + 24))
    # seta: quente → frio, com ramo para o trabalho
    u = eased(min(1.0, local / 2.2))
    ax = 960
    y_start, y_mid, y_end = 470, 545, 620
    d.line((ax, y_start, ax, y_start + (y_end - y_start) * u),
           fill=INK + (255,), width=3)
    if u > 0.98:
        d.polygon(((ax - 9, y_end - 14), (ax + 9, y_end - 14), (ax, y_end)),
                  fill=INK + (255,))
    # ramo
    if u > 0.7:
        v = (u - 0.7) / 0.3
        bx = ax + int(330 * eased(v))
        d.line((ax, y_mid, bx, y_mid), fill=ACCENT + (255,), width=4)
        if v > 0.98:
            d.polygon(((bx - 4, y_mid - 10), (bx - 4, y_mid + 10),
                       (bx + 12, y_mid)), fill=ACCENT + (255,))
            lay = text_layer("TRABALHO", 20, "sans", ACCENT, 400, tracking=5,
                             uppercase=True, weight="Medium")
            frame.alpha_composite(lay, (bx + 26, y_mid - 12))


def curve_points():
    pts = [(0.20, 0.24), (0.34, 0.15), (0.64, 0.20), (0.83, 0.42),
           (0.81, 0.70), (0.64, 0.85), (0.36, 0.81), (0.18, 0.55)]
    out = []
    n = len(pts)
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for j in range(50):
            u = j / 50
            u2, u3 = u * u, u * u * u
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)
            out.append((x, y))
    return out


CURVE = curve_points()


def draw_curve(frame, local, dur):
    d = ImageDraw.Draw(frame)
    ox, oy, sx, sy = 250, 180, 1420, 720
    def P(p):
        return (ox + p[0] * sx, oy + p[1] * sy)
    # eixos
    d.line((ox, oy + sy, ox + sx, oy + sy), fill=SEPIA + (255,), width=2)
    d.line((ox, oy, ox, oy + sy), fill=SEPIA + (255,), width=2)
    for lab, pos in (("V", (ox + sx + 18, oy + sy - 18)),
                     ("P", (ox - 4, oy - 38))):
        lay = text_layer(lab, 26, "italic", SEPIA, 100)
        frame.alpha_composite(lay, pos)
    pts = [P(p) for p in CURVE]
    # área
    fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(fill).polygon(pts, fill=ACCENT + (16,))
    frame.alpha_composite(fill)
    # percurso completo, ténue
    d.line(pts + [pts[0]], fill=SEPIA + (90,), width=2)
    # percurso animado
    u = eased(min(1.0, local / 3.6))
    n = max(2, int(len(pts) * u))
    d.line(pts[:n], fill=ACCENT + (255,), width=6, joint="curve")
    if u < 1.0:
        x, y = pts[n - 1]
    else:
        # O ciclo continua a percorrer-se devagar enquanto a voz cala.
        phase = ((local - 3.6) / 7.5) % 1.0
        idx = int(phase * len(pts)) % len(pts)
        x, y = pts[idx]
    d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=ACCENT + (255,))


def draw_particles(frame, local, dur, rng):
    d = ImageDraw.Draw(frame)
    n = 520
    # posições iniciais e finais determinísticas
    if not hasattr(draw_particles, "cache"):
        r = np.random.default_rng(41)
        half = n // 2
        x0 = np.concatenate([r.uniform(180, 880, half), r.uniform(1040, 1740, n - half)])
        y0 = r.uniform(220, 860, n)
        x1 = r.uniform(220, 1700, n)
        y1 = r.uniform(220, 860, n)
        rad = r.uniform(2.6, 5.4, n)
        ph = r.uniform(0, 2 * np.pi, n)
        col = np.where(np.arange(n) < half, 0, 1)
        draw_particles.cache = (x0, y0, x1, y1, rad, ph, col)
    x0, y0, x1, y1, rad, ph, col = draw_particles.cache
    u = eased(min(1.0, local / (dur * 0.72)))
    t = local
    xs = x0 + (x1 - x0) * u + 11 * np.sin(t * 1.7 + ph)
    ys = y0 + (y1 - y0) * u + 11 * np.cos(t * 1.3 + ph * 1.7)
    for i in range(n):
        c = ACCENT if col[i] == 0 else SEPIA
        r = rad[i]
        d.ellipse((xs[i] - r, ys[i] - r, xs[i] + r, ys[i] + r),
                  fill=c + (235,))
    # membrana
    a = max(0.0, 1 - local / 1.8)
    if a > 0:
        d.line((960, 220, 960, 860), fill=SEPIA + (int(150 * a),), width=3)
    # legenda
    if local > dur * 0.55:
        al = min(1.0, (local - dur * 0.55) / 1.0)
        lay = text_layer("a mistura não se desfaz", 32, "italic", INK, 1200)
        la = lay.getchannel("A").point(lambda v: int(v * al))
        lay = lay.copy()
        lay.putalpha(la)
        frame.alpha_composite(lay, (250, 930))


def draw_arrow(frame, local, dur):
    # fac-símile de Clausius em fundo, esbatido
    bg = duotone("clausius_quote.png", crop=(0.525, 0.872, 0.965, 0.958))
    s = 1600 / bg.width
    bg = bg.resize((1600, int(bg.height * s)), Image.Resampling.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    frame.alpha_composite(bg.convert("RGBA"), ((W - bg.width) // 2, 190))
    d = ImageDraw.Draw(frame)
    u = eased(min(1.0, local / 2.6))
    x0, x1, y = 300, 300 + int(1320 * u), 610
    d.line((x0, y, x1, y), fill=ACCENT + (255,), width=4)
    if u > 0.97:
        d.polygon(((x1 - 18, y - 12), (x1 - 18, y + 12), (x1, y)),
                  fill=ACCENT + (255,))
    lay = text_layer("o sentido do tempo", 40, "italic", INK, 1200)
    frame.alpha_composite(lay, ((W - lay.width) // 2, 720))
    diamond(d, (W - lay.width) // 2 - 32, 744, 8)


def tombstone(formula, note):
    w, h = 560, 250
    rng = np.random.default_rng(9)
    tex = rng.normal(0, 7, (h, w)).astype(np.float32) + 52
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[..., 0] = tex * 0.95
    arr[..., 1] = tex * 0.78
    arr[..., 2] = tex * 0.62
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((2, 2, w - 3, h - 3), radius=8,
                        outline=(150, 128, 105, 210), width=2)
    f = font(70, "italic", "Medium")
    tw = f.getlength(formula)
    d.text(((w - tw) / 2, 52), formula, font=f, fill=IVORY + (255,))
    n = text_layer(note, 15, "sans", (208, 190, 168), w - 60,
                   align="center", tracking=1)
    base.alpha_composite(n, ((w - n.width) // 2, 160))
    return base


def year_counter(local, dur):
    # Um salto: do tempo cosmológico para o tempo da revolução.
    if local < 1.45:
        return "13,8", "mil milhões de anos", INK
    return "1789", "a revolução", ACCENT


# ── composição ─────────────────────────────────────────────────────────────
class Renderer:
    def __init__(self, timing_path=None):
        self.paper = make_paper(W, H)
        self.paper_rgba = self.paper.convert("RGBA")
        self.vignette = make_vignette(W, H)
        self.grain_tiles = [make_grain(512, seed=i) for i in range(8)]
        self.light = make_light(W, H)
        self.covers = {}
        self.plates = {}
        self.labels = {}
        self.subs = {}
        self.end_cache = {}
        self.lines = {}
        self.tomb = {}
        self._safe = {}
        # Por omissão lê o timing da voz rule-based; a variante neural passa
        # --timing build/audio/timing_neural.json para legendas coincidentes.
        tj = Path(timing_path) if timing_path else ROOT / "build/audio/timing.json"
        if tj.exists():
            data = json.loads(tj.read_text(encoding="utf-8"))
            for r in data["lines"]:
                r = dict(r)
                # O timing.json guarda os tempos do guião (sem cartão de
                # título); a montagem desloca tudo por OFFSET.
                r["start"] += OFFSET
                r["end"] += OFFSET
                self.lines[r["id"]] = r
        self.grain_big = self._tile_grain(self.grain_tiles[0])
        self._precompute()

    def _tile_grain(self, tile):
        out = Image.new("RGBA", (W + 512, H + 512))
        for y in range(0, out.height, 512):
            for x in range(0, out.width, 512):
                out.paste(tile, (x, y))
        return out

    def cover(self, name, crop=None, cool=False, contrast=1.0):
        key = (name, crop, cool, contrast)
        if key not in self.covers:
            self.covers[key] = Cover(duotone(name, crop, contrast, cool), W, H)
        return self.covers[key]

    def plate(self, name, crop=None, height=None, width=None, cool=False,
              contrast=1.0, key=None):
        key = key or (name, crop, height, width, cool, contrast)
        if key not in self.plates:
            self.plates[key] = plate_image(name, crop, height, width,
                                           cool=cool, contrast=contrast)
        return self.plates[key]

    def label(self, label, max_width=720, name_size=48, mode="dark", key=None):
        key = key or (tuple(sorted(label.items())), max_width, name_size, mode)
        if key not in self.labels:
            self.labels[key] = label_block(label, max_width, name_size, mode)
        return self.labels[key]

    def sub(self, text, mode, spec=False):
        key = (text, mode, spec)
        if key not in self.subs:
            self.subs[key] = subtitle_layer(text, mode, spec)
        return self.subs[key]

    def line_local(self, shot, local, lead=0.15):
        """Instante local em que a fala indicada por line_id começa."""
        lid = shot.get("line_id")
        if lid and lid in self.lines:
            return local - (self.lines[lid]["start"] - shot["start"]) + lead
        return local

    def safe_bottom(self, shot):
        """Limite inferior para imagens e assinaturas, acima da legenda.

        Considera a legenda mais alta que possa ocorrer no plano (incluindo
        o desfeixo de 0,45 s), para que nenhuma placa pise o texto.
        """
        sid = shot["id"]
        if sid in self._safe:
            return self._safe[sid]
        safe = SUB_BASE - SUB_CLEAR
        if shot.get("sub") in ("light", "dark"):
            for lid, r in self.lines.items():
                if lid in NO_SUB or r["end"] <= shot["start"] or r["start"] >= shot["end"]:
                    continue
                lay = self.sub(r["text"], shot["sub"], lid in SPEC_LINES)
                safe = min(safe, SUB_BASE - lay.height - SUB_CLEAR)
        self._safe[sid] = safe
        return safe

    def _precompute(self):
        pass

    def paper_frame(self, t):
        f = self.paper_rgba.copy()
        # luz muito lenta
        off = int((self.light.width - W) * (0.5 + 0.5 * math.sin(t * 0.11)))
        f.alpha_composite(self.light, (-off, 0))
        return f

    def add_grain(self, frame, t):
        # A camada de grão já está em mosaico e tem 512 px de folga em cada
        # eixo; basta recortar uma janela deslocada por frame.
        ox = int((t * 2.0) % 512)
        oy = int((t * 1.3) % 512)
        layer = self.grain_big.crop((ox, oy, ox + W, oy + H))
        return Image.alpha_composite(frame, layer)

    def compose(self, shot, t):
        kind = shot["kind"]
        local = t - shot["start"]
        dur = shot["end"] - shot["start"]
        u = local / max(0.001, dur)
        frame = self.paper_frame(t)
        spec = shot.get("spec", False)
        safe = self.safe_bottom(shot)
        # Os filetes e as etiquetas instalam-se em ~0,8 s. Nos planos de
        # corte seco não há transição anterior: a moldura já está assente.
        rev = 1.0 if shot["trans"] == "cut" else eased(min(1.0, local / 0.85))
        lab_a = 1.0 if shot["trans"] == "cut" else eased(min(1.0, local / 0.7))
        n_fig = int(shot["id"][1:])

        if kind == "full":
            cov = self.cover(shot["asset"], shot.get("crop"), shot.get("cool", False))
            z, fx, fy = motion_at(shot["motion"], u)
            im = cov.frame(z, fx, fy)
            if shot.get("darken"):
                im = ImageEnhance.Brightness(im).enhance(1 - shot["darken"])
            if shot.get("blur"):
                im = im.filter(ImageFilter.GaussianBlur(shot["blur"]))
            frame = im.convert("RGBA")
            frame.alpha_composite(self.vignette)
            if shot.get("title"):
                talign = shot.get("title_align", "center")
                lay = text_layer(shot["title"], 58, "italic", IVORY, 1500,
                                 align=talign, line_height=1.3)
                ty = 700 - lay.height // 2
                tx = 150 if talign == "left" else (W - lay.width) // 2
                # halo
                halo = lay.copy().filter(ImageFilter.GaussianBlur(8))
                frame.alpha_composite(halo, (tx, ty))
                frame.alpha_composite(lay, (tx, ty))
                if spec:
                    diamond(ImageDraw.Draw(frame),
                            tx - 34 if talign == "left" else tx - 34,
                            ty + 28, 9)
            if shot.get("label"):
                lb = self.label(shot["label"], 620, 44,
                                "light" if shot.get("label_light") else "dark")
                paste_soft(frame, lb, 108 + 5 * math.sin(t * 0.29),
                           96 + 3 * math.sin(t * 0.23 + 1), lab_a)
            paste_footer(frame, shot.get("foot"), "light")
            paste_running_head(frame, t, "light")

        elif kind == "plate":
            lay = shot["layout"]
            # A placa nunca desce à faixa da legenda; o limite depende da
            # fala que calha neste plano (duas linhas -> mais espaço).
            ph = min(900, int(shot.get("plate_h", 780) * 1.10),
                     max(360, safe - 150))
            pl = self.plate(shot["asset"], shot.get("crop"),
                            height=ph, cool=shot.get("cool", False))
            empty = ("left" if lay == "plate-right" else
                     "right" if lay == "plate-left" else None)
            engrave_page(frame, t, side=empty, watermark=bool(empty), reveal=rev)
            if lay == "plate-right":
                px, py = 1080, max(80, (H - pl.height) // 2 - 10)
                lb = self.label(shot["label"], 760, 48)
                lx, ly = 130, py + (pl.height - lb.height) // 2
            elif lay == "plate-left":
                px, py = 220, max(80, (H - pl.height) // 2 - 10)
                lb = self.label(shot["label"], 700, 48)
                lx, ly = px + pl.width + 100, py + (pl.height - lb.height) // 2
            else:  # center
                px, py = (W - pl.width) // 2, max(100, (H - pl.height) // 2 - 100)
                lb = self.label(shot["label"], 1100, 44)
                lx, ly = (W - lb.width) // 2, min(safe - lb.height - 8,
                                                  py + pl.height + 30)
            # deriva suave da placa e da etiqueta (movimento de atlas)
            dx = int(6 * math.sin(t * 0.31))
            dy = int(3 * math.sin(t * 0.24 + 1))
            paste_plate(frame, pl, px + dx, py + dy)
            paste_soft(frame, lb, lx + 4 * math.sin(t * 0.21 + 0.6),
                       ly + 3 * math.sin(t * 0.19), lab_a)
            figure_mark(frame, px + dx, max(112, py + dy - 34),
                        f"EST. {n_fig:02d}", lab_a)
            if shot.get("signature"):
                sig = self.signature(shot["signature"], 250)
                paste_soft(frame, sig, lx + lb.width - sig.width,
                           min(safe - sig.height - 6, ly + lb.height + 10), lab_a)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "clock":
            engrave_page(frame, t, side="right", reveal=rev)
            ph = min(shot.get("plate_h", 820), max(360, safe - 160))
            pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
            px, py = 150, max(90, (H - pl.height) // 2 - 20)
            paste_plate(frame, pl, px, py)
            figure_mark(frame, px, max(112, py - 34), f"EST. {n_fig:02d}", lab_a)
            lb = self.label(shot["label"], 620, 44)
            paste_soft(frame, lb, 1130 + 4 * math.sin(t * 0.23),
                       640 + 3 * math.sin(t * 0.19 + 0.7), lab_a)
            # contador: a passagem do tempo cosmológico para 1789 é um
            # desvanecimento curto, não um corte.

            big_b, small_b, col_b = year_counter(local, dur)
            bl = text_layer(big_b, 168, "sans", col_b, 700, align="center",
                            weight="Light")
            paste_soft(frame, bl, 1130, 300, lab_a)
            sl = text_layer(small_b, 20, "sans", SEPIA, 600, tracking=4,
                            uppercase=True, weight="Medium")
            paste_soft(frame, sl, 1130 + (bl.width - sl.width) // 2, 490, lab_a)
            d = ImageDraw.Draw(frame)
            rule(d, 1130, 570, 1130 + max(bl.width, 380), lab_a)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "diptych":
            engrave_page(frame, t, reveal=rev)
            left = shot["left"]
            right = shot["right"]
            pl = self.plate(left["asset"], left.get("crop"), width=800)
            pr = self.plate(right["asset"], right.get("crop"), width=800)
            y = 168 + int(4 * math.sin(t * 0.27))
            paste_plate(frame, pl, 130, y)
            paste_plate(frame, pr, 990, y)
            figure_mark(frame, 130, 118, f"EST. {n_fig:02d}a", lab_a)
            figure_mark(frame, 990, 118, f"EST. {n_fig:02d}b", lab_a)
            cl = caption_layer(left["caption"], 23, SEPIA, 2, True)
            cr = caption_layer(right["caption"], 23, SEPIA, 2, True)
            paste_soft(frame, cl, 130, y + pl.height + 18, lab_a)
            paste_soft(frame, cr, 990, y + pr.height + 18, lab_a)
            d = ImageDraw.Draw(frame)
            d.line((960, 160, 960, min(920, y + max(pl.height, pr.height) + 40)),
                   fill=SEPIA + (int(70 * rev),), width=1)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "collage":
            engrave_page(frame, t, reveal=rev)
            ph = min(880, max(400, safe - 180))
            pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
            px, py = 1090, 100
            paste_plate(frame, pl, px, py)
            figure_mark(frame, px - 140, 118, f"EST. {n_fig:02d}", lab_a)
            ins = shot["inset"]
            pi = self.plate(ins["asset"], ins.get("crop"),
                            height=ins.get("height", 360))
            iy = 110 + int(5 * math.sin(t * 0.26))
            paste_plate(frame, pi, 160, iy)
            figure_mark(frame, 430, 88, f"EST. {n_fig:02d}b", lab_a)
            cap = caption_layer("1803 · folha inteira", 18, SEPIA, 3)
            paste_soft(frame, cap, 160, iy + pi.height + 10, lab_a)
            y = iy + pi.height + 34
            ins2 = shot.get("inset2")
            if ins2:
                p2 = self.plate(ins2["asset"], ins2.get("crop"),
                                height=ins2.get("height", 110))
                paste_plate(frame, p2, 160, y)
                paste_soft(frame, caption_layer(ins2.get("caption", ""), 16,
                                                SEPIA, 1),
                           160, y + p2.height + 6, lab_a)
                y += p2.height + 34
            lb = self.label(shot["label"], 760, 48)
            paste_soft(frame, lb, 160 + 4 * math.sin(t * 0.2 + 0.4), y, lab_a)
            sig = self.signature(shot["signature"], 230)
            paste_soft(frame, sig, px + pl.width - sig.width,
                       min(py + pl.height - sig.height - 12, 830), lab_a)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "medallion":
            engrave_page(frame, t, reveal=rev)
            im = duotone(shot["asset"], shot.get("crop"))
            h = min(shot.get("medallion_h", 560), max(320, safe - 320))
            im = im.resize((int(im.width * h / im.height), h),
                           Image.Resampling.LANCZOS)
            mask = Image.new("L", im.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, im.width, im.height), fill=255)
            im = im.convert("RGBA")
            im.putalpha(mask)
            ring = Image.new("RGBA", (im.width + 8, im.height + 8), (0, 0, 0, 0))
            rd = ImageDraw.Draw(ring)
            rd.ellipse((2, 2, ring.width - 3, ring.height - 3),
                       outline=SEPIA + (int(255 * rev),), width=3)
            ring.alpha_composite(im, (4, 4))
            mx, my = 1060 + int(5 * math.sin(t * 0.25)), 240 + int(3 * math.sin(t * 0.2))
            paste_soft(frame, ring, mx, my, lab_a)
            figure_mark(frame, mx, max(112, my - 36), f"FIG. {n_fig:02d}", lab_a)
            lb = self.label(shot["label"], 820, 48)
            paste_soft(frame, lb, 150 + 4 * math.sin(t * 0.18 + 0.5),
                       300 + 3 * math.sin(t * 0.22), lab_a)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "quote":
            engrave_page(frame, t, reveal=rev)
            im = duotone(shot["asset"], shot.get("crop"))
            if shot["asset"].startswith("carnot"):
                width = 1500
            elif shot["asset"].startswith("clausius"):
                width = 1600
            else:
                width = 1400
            im = im.resize((width, int(im.height * width / im.width)),
                           Image.Resampling.LANCZOS)
            im = texture_multiply(im)
            # janela de luz: o realce instala-se devagar, sem saltos
            hx0 = hy0 = hx1 = hy1 = None
            hi_a = eased(min(1.0, local / 1.3))
            if shot.get("highlight"):
                hx0, hy0, hx1, hy1 = shot["highlight"]
                mask = Image.new("L", im.size, 255)
                md = ImageDraw.Draw(mask)
                md.rectangle((int(hx0 * im.width), int(hy0 * im.height),
                              int(hx1 * im.width), int(hy1 * im.height)),
                             fill=0)
                mask = mask.filter(ImageFilter.GaussianBlur(16))
                dim = Image.new("RGBA", im.size, SEPIA + (0,))
                dim.putalpha(Image.eval(
                    mask, lambda v: int(v * (58 + 46 * hi_a) / 255)))
                im = im.convert("RGBA")
                im.alpha_composite(dim)
            else:
                im = im.convert("RGBA")
            px, py = (W - im.width) // 2, shot.get("plate_y", 90)
            paste_plate(frame, im, px, py)
            if hx0 is not None:
                d = ImageDraw.Draw(frame)
                d.rectangle((px + int(hx0 * im.width), py + int(hy0 * im.height),
                             px + int(hx1 * im.width), py + int(hy1 * im.height)),
                            outline=ACCENT + (int((50 + 12 * math.sin(t * 0.8)) * hi_a),),
                            width=1)
            mx = px + im.width + 14 if W - (px + im.width) >= 140 else px + 12
            figure_mark(frame, mx, 118, f"FACS. {n_fig:02d}", lab_a,
                        color=SEPIA)
            if shot.get("caption"):
                cap = caption_layer(shot["caption"], 20, SEPIA, 1)
                paste_soft(frame, cap, px, py + im.height + 18, lab_a)
            q = text_layer(shot["quote"], 40, "italic", INK, 1450,
                           align="center", line_height=1.3)
            qy = min(safe - q.height - 8,
                     py + im.height + (90 if shot.get("caption") else 40))
            paste_soft(frame, q, (W - q.width) // 2, qy, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "macro":
            im = duotone(shot["asset"], shot.get("crop"))
            im = im.resize((1500, int(im.height * 1500 / im.width)),
                           Image.Resampling.LANCZOS)
            im = texture_multiply(im)
            # realce da palavra
            im = im.convert("RGBA")
            px, py = (W - im.width) // 2, 150
            paste_plate(frame, im, px, py)
            cap = caption_layer(shot["caption"], 20, SEPIA, 1)
            frame.alpha_composite(cap, (px, py + im.height + 16))
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "bars":
            engrave_page(frame, t, reveal=rev)
            figure_mark(frame, 250, 148, f"FIG. {n_fig:02d}", lab_a)
            draw_bars(frame, t, local, dur)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "curve":
            engrave_page(frame, t, reveal=rev)
            figure_mark(frame, 250, 148, f"FIG. {n_fig:02d}", lab_a)
            draw_curve(frame, local, dur)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "particles":
            engrave_page(frame, t, reveal=rev)
            figure_mark(frame, 250, 148, f"FIG. {n_fig:02d}", lab_a)
            draw_particles(frame, local, dur, None)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "arrow":
            engrave_page(frame, t, reveal=rev)
            figure_mark(frame, 300, 148, f"FIG. {n_fig:02d}", lab_a)
            draw_arrow(frame, local, dur)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "boltzmann":
            engrave_page(frame, t, reveal=rev)
            ph = min(880, max(420, safe - 180))
            pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
            px, py = 1100, 100
            paste_plate(frame, pl, px, py)
            figure_mark(frame, px - 140, 118, f"EST. {n_fig:02d}", lab_a)
            lb = self.label(shot["label"], 760, 48)
            ly = 150 + 3 * math.sin(t * 0.24 + 0.5)
            paste_soft(frame, lb, 150 + 4 * math.sin(t * 0.2), ly, lab_a)
            if shot.get("fac"):
                fac = self.plate(shot["fac"], shot.get("fac_crop"), width=760)
                fy = int(ly + lb.height + 18)
                paste_plate(frame, fac, 150, fy)
                figure_mark(frame, 150, max(112, fy - 30),
                            f"FACS. {n_fig:02d}", lab_a)
                paste_soft(frame, caption_layer(shot.get("fac_caption", ""),
                                                17, SEPIA, 1),
                           150, fy + fac.height + 8, lab_a)
                tr = text_layer(shot.get("fac_translation", ""), 23, "italic",
                                INK, 760, line_height=1.25)
                paste_soft(frame, tr, 150,
                           min(safe - tr.height - 6, fy + fac.height + 30),
                           lab_a)
            # A fotografia de 1902 já traz a assinatura na chapa: não se
            # sobrepõe uma segunda assinatura renderizada.
            tkey = (shot["formula"], shot["formula_note"])
            if tkey not in self.tomb:
                self.tomb[tkey] = tombstone(*tkey)
            paste_soft(frame, self.tomb[tkey], 170, min(safe - 250, 660), lab_a)
            paste_footer(frame, shot.get("foot"), "dark")
            paste_running_head(frame, t, "dark")

        elif kind == "dossier":
            frame = self.dossier_card(shot, t, local, dur, rev, lab_a,
                                      n_fig, safe)

        elif kind == "title":
            frame = self.title_card(shot, t, local, dur, rev)

        elif kind == "recap":
            frame = self.recap_card(shot, t, local, dur, rev, n_fig)

        elif kind == "question":
            frame = self.question_card(shot, t, local, dur, rev, n_fig)

        elif kind == "statement":
            frame = self.statement_card(shot, t, local, dur, rev, n_fig)

        elif kind == "closing":
            frame = self.closing_card(shot, t, local, dur, rev)

        return frame.convert("RGB")

    def signature(self, name, width):
        key = ("sig", name, width)
        if key not in self.plates:
            im = load_asset(name).convert("RGBA")
            bbox = im.getchannel("A").getbbox()
            if bbox:
                im = im.crop(bbox)
            im = im.resize((width, int(im.height * width / im.width)),
                           Image.Resampling.LANCZOS)
            a = im.getchannel("A").point(lambda v: int(v * 0.78))
            im.putalpha(a)
            self.plates[key] = im
        return self.plates[key]

    def dossier_card(self, shot, t, local, dur, rev=1.0, lab_a=1.0,
                     n_fig=9, safe=920):
        """Retrato + fac-símile primário, com original e tradução própria."""
        frame = self.paper_frame(t)
        engrave_page(frame, t, side="right", watermark=True, reveal=rev)
        ph = min(shot.get("plate_h", 540), max(360, safe - 280))
        pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
        px, py = 1230, 130
        paste_plate(frame, pl, px, py)
        figure_mark(frame, px, max(112, py - 34), f"EST. {n_fig:02d}", lab_a)
        if shot.get("signature"):
            sig = self.signature(shot["signature"], 230)
            paste_soft(frame, sig, px + pl.width - sig.width,
                       min(safe - sig.height - 8, py + pl.height + 12), lab_a)
        lb = self.label(shot["label"], 760, 48)
        ly = 140
        paste_soft(frame, lb, 150 + 4 * math.sin(t * 0.21),
                   ly + 3 * math.sin(t * 0.19), lab_a)
        fac = self.plate(shot["fac"], shot.get("fac_crop"), width=880)
        fy = ly + lb.height + 20
        if fy + fac.height + 90 > safe:
            sc = max(0.4, (safe - fy - 90) / fac.height)
            fac = fac.resize((int(fac.width * sc), int(fac.height * sc)),
                             Image.Resampling.LANCZOS)
        paste_plate(frame, fac, 150, fy)
        figure_mark(frame, 150, max(112, fy - 30), f"FACS. {n_fig:02d}", lab_a)
        cap = caption_layer(shot.get("fac_caption", ""), 17, SEPIA, 1)
        paste_soft(frame, cap, 150, fy + fac.height + 10, lab_a)
        tr = text_layer(shot.get("fac_translation", ""), 24, "italic", INK,
                        880, line_height=1.25)
        ty = fy + fac.height + 34
        paste_soft(frame, tr, 150, min(safe - tr.height - 6, ty), lab_a)
        paste_footer(frame, shot.get("foot"), "dark")
        paste_running_head(frame, t, "dark")
        return frame

    def title_card(self, shot, t, local, dur, rev=1.0):
        frame = self.paper_frame(t)
        engrave_page(frame, t, side="right", watermark=True, reveal=rev)
        if shot.get("ghost"):
            g = duotone(shot["ghost"])
            g = g.resize((W, H), Image.Resampling.LANCZOS)
            g = g.convert("RGBA")
            ga = g.getchannel("A").point(lambda v: int(v * 0.13))
            g.putalpha(ga)
            frame.alpha_composite(g)
        d = ImageDraw.Draw(frame)
        d.line((150, 140, 150 + (W - 300) * rev, 140),
               fill=SEPIA + (int(80 * rev),), width=1)
        tsize = shot.get("title_size", 112)
        title = text_layer(shot["title"], tsize, "serif", INK, 1600,
                           tracking=3, weight="Medium")
        sub = text_layer(shot["subtitle"], 42, "italic", SEPIA, 1500) if shot.get("subtitle") else None
        kick = text_layer(shot["kicker"], 18, "sans", SEPIA, 800, tracking=5,
                          uppercase=True, weight="Medium") if shot.get("kicker") else None
        a = min(1.0, local / 0.45) * min(1.0, (dur - local) / 0.5)
        items = [(title, 150, 360)]
        if sub is not None:
            items.append((sub, 154, 540))
        if kick is not None:
            items.append((kick, 154, 960))
        for lay, x, y in items:
            la = lay.getchannel("A").point(lambda v: int(v * max(0, a)))
            lay = lay.copy()
            lay.putalpha(la)
            frame.alpha_composite(lay, (x, y))
        # Acentos acima do título: um filete a y=512 atravessava «o que»
        # no cartão de S13 e podia colidir com o subtítulo de S20.
        d.line((150, 330, 270, 330), fill=ACCENT + (int(255 * a),), width=2)
        if shot.get("spec") and not shot.get("subtitle"):
            diamond(d, 122, 402, 9)
        # segunda pergunta (S13)
        if shot.get("second"):
            start = 3.0
            a2 = max(0.0, min(1.0, (local - start) / 0.8))
            q2 = text_layer(shot["second"], 64, "italic", INK, 1400)
            q2a = q2.getchannel("A").point(lambda v: int(v * a2))
            q2 = q2.copy()
            q2.putalpha(q2a)
            frame.alpha_composite(q2, (170, 620))
            if a2 > 0:
                diamond(d, 140, 650, 9)
        return frame

    def recap_card(self, shot, t, local, dur, rev=1.0, n_fig=36):
        frame = self.paper_frame(t)
        engrave_page(frame, t, side="right", watermark=True, reveal=rev)
        d = ImageDraw.Draw(frame)
        kick = text_layer("RECAPITULAÇÃO", 18, "sans", ACCENT, 800, tracking=5,
                          uppercase=True, weight="Medium")
        paste_soft(frame, kick, 170, 206, rev)
        figure_mark(frame, 1548, 206, f"FIG. {n_fig:02d}", rev)
        rule(d, 170, 260, 1660, rev)
        d.line((174, 310, 174, 800), fill=SEPIA + (int(34 * rev),), width=1)
        lines = [
            "Da máquina a vapor aos limites da matéria.",
            "A termodinâmica mostra o que é possível — e o que não é.",
            "O mesmo perguntamos à informação e às ideias.",
        ]
        y = 306
        for i, text in enumerate(lines):
            num = text_layer(f"{i+1:02d}", 20, "sans", ACCENT, 70,
                             weight="Medium")
            paste_soft(frame, num, 186, y + 6, max(0.55, rev))
            diamond(d, 174, y + 46, 6,
                    ACCENT + (int(190 * max(rev, 0.45)),))
            lay = text_layer(text, 56, "serif", INK, 1440, line_height=1.2)
            a = 0.16
            if i + 1 < shot["line"]:
                a = 0.34
            elif i + 1 == shot["line"]:
                ll = self.line_local(shot, local, lead=0.0)
                a = max(0.16, min(1.0, ll / 0.7))
            paste_soft(frame, lay, 240, y, a)
            rule(d, 240, y + 122, 1660, rev)
            y += 158
        diamond(d, 960, 818, 6, ACCENT + (int(170 * rev),))
        paste_running_head(frame, t, "dark")
        return frame

    def question_card(self, shot, t, local, dur, rev=1.0, n_fig=39):
        frame = self.paper_frame(t)
        engrave_page(frame, t, side="right", watermark=True, reveal=rev)
        d = ImageDraw.Draw(frame)
        kick = text_layer("EM ABERTO", 18, "sans", ACCENT, 800, tracking=5,
                          uppercase=True, weight="Medium")
        paste_soft(frame, kick, 170, 206, rev)
        figure_mark(frame, 1548, 206, f"Q. {n_fig-38:02d} / 03", rev)
        rule(d, 170, 260, 1660, rev)
        rule(d, 240, 336, 1680, rev)
        rule(d, 240, 632, 1680, rev)
        for cx, cy in ((240, 336), (1680, 336), (240, 632), (1680, 632)):
            d.line((cx, cy - 8, cx, cy + 8), fill=SEPIA + (int(80 * rev),), width=1)
        ll = self.line_local(shot, local, lead=0.0)
        a = min(1.0, max(0.0, ll / 0.8))
        lay = text_layer(shot["text"], 68, "sans_italic", INK, 1400,
                         align="center", line_height=1.25, weight="Light Italic")
        paste_soft(frame, lay, (W - lay.width) // 2, 392, a)
        diamond(d, 960, 356, 7, ACCENT + (int(190 * a),))
        d.line((900, 632, 1020, 632), fill=ACCENT + (int(180 * a),), width=2)
        for cx in (240, 1680):
            d.line((cx, 624, cx, 640), fill=ACCENT + (int(130 * a),), width=2)
        if shot.get("foot"):
            fl = text_layer(shot["foot"], 18, "sans", SEPIA, 1300,
                            align="center", line_height=1.4)
            paste_soft(frame, fl, (W - fl.width) // 2, 850, rev)
            d.line((W // 2 - 100, 820, W // 2 - 24, 820),
                   fill=ACCENT + (int(120 * rev),), width=1)
            diamond(d, W // 2, 820, 5, ACCENT + (int(150 * rev),))
            d.line((W // 2 + 24, 820, W // 2 + 100, 820),
                   fill=ACCENT + (int(120 * rev),), width=1)
        paste_running_head(frame, t, "dark")
        return frame

    def statement_card(self, shot, t, local, dur, rev=1.0, n_fig=42):
        frame = self.paper_frame(t)
        engrave_page(frame, t, side="right", watermark=True, reveal=rev)
        d = ImageDraw.Draw(frame)
        figure_mark(frame, 1548, 206, f"FIG. {n_fig:02d}", rev)
        rule(d, 170, 260, 1660, rev)
        rule(d, 250, 344, 1670, rev)
        rule(d, 250, 638, 1670, rev)
        for cx, cy in ((250, 344), (1670, 344), (250, 638), (1670, 638)):
            d.line((cx, cy - 8, cx, cy + 8), fill=SEPIA + (int(80 * rev),), width=1)
        ll = self.line_local(shot, local, lead=0.0)
        a = min(1.0, max(0.0, ll / 0.9))
        lay = text_layer(shot["text"], 68, "italic", INK, 1400,
                         align="center", line_height=1.3)
        paste_soft(frame, lay, (W - lay.width) // 2, 400, a)
        diamond(d, 960, 364, 8, ACCENT + (int(200 * max(a, 0.35)),))
        d.line((900, 638, 1020, 638), fill=ACCENT + (int(160 * max(a, 0.3)),), width=2)
        paste_running_head(frame, t, "dark")
        return frame

    def closing_card(self, shot, t, local, dur, rev=1.0):
        frame = self.paper_frame(t)
        # Sem marca nem logótipo: apenas a estrutura de uma página de atlas.
        engrave_page(frame, t, side="right", watermark=True, reveal=rev)
        d = ImageDraw.Draw(frame)
        rule(d, 240, 300, 1680, rev)
        rule(d, 240, 748, 1680, rev)
        for cx, cy in ((240, 300), (1680, 300), (240, 748), (1680, 748)):
            d.line((cx, cy - 8, cx, cy + 8), fill=SEPIA + (int(70 * rev),), width=1)
        ll = self.line_local(shot, local, lead=0.0)
        a = min(1.0, max(0.0, ll / 1.0))
        ty = 362
        lay = text_layer(shot["text"], 86, "serif", INK, 1500,
                         align="center", line_height=1.18, weight="Medium")
        paste_soft(frame, lay, (W - lay.width) // 2, ty, a)
        diamond(d, W // 2, 334, 7, ACCENT + (int(200 * a),))
        # Definição do «Carnot da máquina que pensa»: itálico, 34 px, 34 px
        # abaixo do texto principal e sempre acima da regra inferior (y=748).
        sub = shot.get("subtitle")
        if sub:
            sl = text_layer(sub, 34, "italic", INK, 1500,
                            align="center", line_height=1.22)
            sy = min(ty + lay.height + 34, 740 - sl.height)
            oy = sy - 26
            paste_soft(frame, sl, (W - sl.width) // 2, sy, a)
        else:
            sy = 740
            oy = 680
        d.line((W // 2 - 90, oy, W // 2 - 20, oy),
               fill=ACCENT + (int(220 * a),), width=2)
        diamond(d, W // 2, oy, 6, ACCENT + (int(220 * a),))
        d.line((W // 2 + 20, oy, W // 2 + 90, oy),
               fill=ACCENT + (int(220 * a),), width=2)
        # escurece no fim
        fade = min(1.0, max(0.0, (dur - local) / 1.4))
        if fade < 1:
            veil = Image.new("RGBA", (W, H), PAPER + (int(255 * (1 - fade)),))
            frame.alpha_composite(veil)
        return frame

    def end_frame(self, shot):
        if shot["id"] not in self.end_cache:
            self.end_cache[shot["id"]] = self.compose(shot, shot["end"] - 0.001)
        return self.end_cache[shot["id"]]

    def subtitle_at(self, t):
        best = None
        for lid, r in self.lines.items():
            if lid in NO_SUB:
                continue
            a = r["start"] - 0.15
            b = r["end"] + 0.45
            if a <= t <= b:
                if best is None or r["start"] > best["start"]:
                    best = r
        return best


def shot_at(t):
    for s in SHOTS:
        if s["start"] <= t < s["end"]:
            return s
    return SHOTS[-1]


def prev_shot(shot):
    idx = SHOTS.index(shot)
    return SHOTS[idx - 1] if idx > 0 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=0)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--stills", type=str, default="")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--out", type=str, default="build/animatic_v04.mp4")
    ap.add_argument("--timing", type=str, default="build/audio/timing.json",
                    help="ficheiro de falas/legendas (ex.: "
                         "build/audio/timing_neural.json)")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", type=str, default="medium")
    ap.add_argument("--hw", action="store_true",
                    help="codificar H.264 por hardware (VAAPI, /dev/dri/renderD128)")
    ap.add_argument("--review", action="store_true")
    args = ap.parse_args()

    timing_path = Path(args.timing)
    if not timing_path.is_absolute():
        timing_path = ROOT / timing_path
    r = Renderer(timing_path)

    if args.stills:
        outdir = ROOT / "build/review/stills"
        outdir.mkdir(parents=True, exist_ok=True)
        for tok in args.stills.split(","):
            t = float(tok)
            shot = shot_at(t)
            frame = r.compose(shot, t)
            # transição
            if shot["trans"] != "cut" and t < shot["start"] + shot["trans_dur"]:
                p = prev_shot(shot)
                if p:
                    a = (t - shot["start"]) / shot["trans_dur"]
                    a = eased(a)
                    if shot["trans"] == "paper":
                        if a < 0.5:
                            frame = Image.blend(r.end_frame(p), r.paper, a * 2)
                        else:
                            frame = Image.blend(r.paper, frame, (a - 0.5) * 2)
                    else:
                        frame = Image.blend(r.end_frame(p), frame, a)
            frame = r.add_grain(frame.convert("RGBA"), t)
            sub = r.subtitle_at(t)
            if sub and shot.get("sub") in ("light", "dark"):
                lay = r.sub(sub["text"], shot["sub"],
                            sub["id"] in SPEC_LINES)
                a = min(1.0, (t - (sub["start"] - 0.15)) / 0.3,
                        ((sub["end"] + 0.45) - t) / 0.3)
                la = lay.getchannel("A").point(lambda v: int(v * max(0, a)))
                lay = lay.copy()
                lay.putalpha(la)
                frame.alpha_composite(lay, ((W - lay.width) // 2,
                                            1000 - lay.height))
            p = outdir / f"t{t:06.1f}.jpg"
            frame.convert("RGB").save(p, quality=92)
            print("still", p.relative_to(ROOT))
        return

    duration = args.seconds or TOTAL
    start = args.start
    total = int(duration * FPS)
    first = int(start * FPS)
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)

    if not args.no_audio:
        subprocess.run([sys.executable, str(ROOT / "build/audio.py")], check=True)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-",
    ]
    if not args.no_audio:
        cmd += ["-i", str(ROOT / "build/audio/final.wav")]
    if args.hw:
        # VAAPI: o valor de --crf é usado como QP (equivalente aproximado).
        cmd += ["-vaapi_device", "/dev/dri/renderD128",
                "-vf", "format=nv12,hwupload",
                "-c:v", "h264_vaapi", "-qp", str(args.crf),
                "-movflags", "+faststart"]
    else:
        cmd += ["-c:v", "libx264", "-preset", args.preset,
                "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                "-movflags", "+faststart"]
    if not args.no_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for f in range(first, first + total):
        t = f / FPS
        shot = shot_at(t)
        frame = r.compose(shot, t)
        if shot["trans"] != "cut" and t < shot["start"] + shot["trans_dur"]:
            p = prev_shot(shot)
            if p:
                a = (t - shot["start"]) / shot["trans_dur"]
                a = eased(a)
                if shot["trans"] == "paper":
                    if a < 0.5:
                        frame = Image.blend(r.end_frame(p), r.paper, a * 2)
                    else:
                        frame = Image.blend(r.paper, frame, (a - 0.5) * 2)
                else:
                    frame = Image.blend(r.end_frame(p), frame, a)
        frame = r.add_grain(frame.convert("RGBA"), t)
        sub = r.subtitle_at(t)
        if sub and shot.get("sub") in ("light", "dark"):
            lay = r.sub(sub["text"], shot["sub"], sub["id"] in SPEC_LINES)
            a = min(1.0, (t - (sub["start"] - 0.15)) / 0.3,
                    ((sub["end"] + 0.45) - t) / 0.3)
            la = lay.getchannel("A").point(lambda v: int(v * max(0, a)))
            lay = lay.copy()
            lay.putalpha(la)
            frame.alpha_composite(lay, ((W - lay.width) // 2, 1000 - lay.height))
        proc.stdin.write(frame.convert("RGB").tobytes())
        if f % 250 == 0:
            print(f"quadro {f}/{first + total} — {t:6.1f}s", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falhou")
    try:
        shown = out.relative_to(ROOT)
    except ValueError:
        shown = out
    print("Render:", shown)


if __name__ == "__main__":
    main()
