#!/usr/bin/env python3
"""A Seta do Tempo — renderizador 0.6.

Sistema editorial moderno: fundo quase liso, Space Grotesk + Inter, recortes
vintage tratados como conteúdo (duotone neutro), uma legenda por plano e um
único crédito no rodapé. Sem moldura, cabeça corrente, marcas FIG./EST. nem
assinaturas renderizadas.

Um comando:
    python3 build/render.py --timing build/audio/timing_neural.json

Saída: build/animatic_v06.mp4 (1920×1080, 25 fps, 298,0 s). Tudo é desenhado
por código (PIL/NumPy) a partir de assets de domínio público / CC; nenhuma
imagem gerada por IA.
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
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
from timeline import (OFFSET, TOTAL, SHOTS, SCENES, NO_SUB,  # noqa: E402
                      SPEC_LINES)

# ── paleta editorial ───────────────────────────────────────────────────────
PAPER = (244, 241, 234)      # #F4F1EA
IVORY = (250, 247, 240)      # #FAF7F0 — texto sobre imagem
INK = (23, 23, 23)           # #171717
GRAY = (108, 104, 96)        # #6C6860
ACCENT = (208, 74, 43)       # #D04A2B — vermelho-óxido
DUO_BLACK = (26, 24, 22)     # #1A1816
DUO_WHITE = (246, 242, 234)  # #F6F2EA
DUO_MID = (134, 126, 116)    # #867E74

W, H, FPS = 1920, 1080, 25

# A legenda falada ocupa a faixa y≈908–1000; o crédito único fica a y≈1042.
SUB_BASE = 1000
SUB_CLEAR = 14
FOOT_Y = 1042
MARGIN_X = 108

# Tamanhos de texto ligados a design.sizes (ver apply_design).
SIZE_NAME = 31
SIZE_NOTE = 21
SIZE_SPOKEN = 34
SIZE_FOOTER = 13
SIZE_RECAP = 52

# Tamanhos de tipografia ligados a design.typography (ver apply_design).
TYPE_FULL_TITLE = 58
TYPE_QUESTION = 74
TYPE_STATEMENT = 64
TYPE_CLOSING = 84
TYPE_CLOSING_SUB = 30
TYPE_CAPTION = 18
TYPE_YEAR = 160
TYPE_YEAR_NOTE = 20
TYPE_FORMULA = 56
TYPE_FORMULA_NOTE = 15
TYPE_ARROW_LABEL = 38
TYPE_QUOTE = 38
TYPE_TITLE = 112
TYPE_TITLE_SUB = 30
TYPE_TITLE_KICKER = 14
TYPE_TITLE_SECOND = 56
TYPE_RECAP_INDEX = 15
TYPE_BARS_LABEL = 18
TYPE_CURVE_LABEL = 22
TYPE_PARTICLE_NOTE = 30
TYPE_FAC_TRANSLATION = 23
TYPE_QUESTION_FOOT = 16

# Âncoras de composição ligadas a design.layout (ver apply_design).
LAYOUT_TITLE_Y = 700
LAYOUT_TITLE_LEFT_X = 150
LAYOUT_LABEL_MIN_Y = 120
LAYOUT_LABEL_X = 150
LAYOUT_QUESTION_X = 140
LAYOUT_QUESTION_Y = 340
LAYOUT_STATEMENT_Y = 400
LAYOUT_CLOSING_Y = 350
LAYOUT_CLOSING_SUB_MAX_Y = 820
LAYOUT_RECAP_X = 220
LAYOUT_RECAP_Y = 300
LAYOUT_RECAP_INDEX_X = 140
LAYOUT_RECAP_STEP = 170
LAYOUT_PLATE_RIGHT_X = 1080
LAYOUT_PLATE_RIGHT_LABEL_X = 130
LAYOUT_PLATE_LEFT_X = 220
LAYOUT_PLATE_CENTER_Y_OFFSET = 130
LAYOUT_CLOCK_PLATE_X = 150
LAYOUT_CLOCK_LABEL_X = 1130
LAYOUT_CLOCK_LABEL_Y = 625
LAYOUT_CLOCK_YEAR_Y = 300
LAYOUT_DIPTYCH_X = 130
LAYOUT_COLLAGE_INSET_X = 160
LAYOUT_MEDALLION_X = 1060
LAYOUT_MEDALLION_Y = 240
LAYOUT_DOSSIER_PLATE_X = 1230
LAYOUT_DOSSIER_PLATE_Y = 130
LAYOUT_BOLTZMANN_PLATE_X = 1100
LAYOUT_BOLTZMANN_PLATE_Y = 100
LAYOUT_TITLE_CARD_X = 120
LAYOUT_TITLE_CARD_Y = 360
LAYOUT_TITLE_CARD_SECOND_Y = 340
LAYOUT_ARROW_X0 = 300
LAYOUT_ARROW_Y = 610
LAYOUT_ARROW_LABEL_Y = 720
LAYOUT_FULL_TITLE_WIDTH = 1500
LAYOUT_QUESTION_WIDTH = 1450
LAYOUT_STATEMENT_WIDTH = 1450
LAYOUT_CLOSING_WIDTH = 1500
LAYOUT_QUOTE_WIDTH = 1450
LAYOUT_CAPTION_WIDTH = 1400
LAYOUT_TITLE_WIDTH = 1600
LAYOUT_YEAR_WIDTH = 700


def rgb(t):
    """#RRGGBB (ou #RGB) → tuplo RGB; erro explícito para valores inválidos."""
    if not isinstance(t, str) or not t.startswith("#"):
        raise ValueError(f"cor inválida {t!r}: esperado '#RRGGBB'")
    h = t[1:]
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):
        raise ValueError(f"cor inválida {t!r}: esperado '#RRGGBB'")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ── fontes ─────────────────────────────────────────────────────────────────
FONTS = {
    "display": ROOT / "build/fonts/SpaceGrotesk.ttf",
    "sans": ROOT / "build/fonts/Inter.ttf",
    "sans_italic": ROOT / "build/fonts/Inter-Italic.ttf",
}
# Os nomes antigos são aliases: nenhum texto renderizado usa EB Garamond.
_LEGACY_KIND = {"serif": "display", "italic": "sans_italic"}
_font_cache = {}

# Valores de origem (sem --spec); servem também para repor omissões ao aplicar
# uma design parcial numa mesma sessão.
_DESIGN_DEFAULTS = {
    "PAPER": PAPER, "IVORY": IVORY, "INK": INK, "GRAY": GRAY, "ACCENT": ACCENT,
    "DUO_BLACK": DUO_BLACK, "DUO_WHITE": DUO_WHITE, "DUO_MID": DUO_MID,
    "SUB_BASE": SUB_BASE, "SUB_CLEAR": SUB_CLEAR, "FOOT_Y": FOOT_Y,
    "MARGIN_X": MARGIN_X,
    "SIZE_NAME": SIZE_NAME, "SIZE_NOTE": SIZE_NOTE,
    "SIZE_SPOKEN": SIZE_SPOKEN, "SIZE_FOOTER": SIZE_FOOTER,
    "SIZE_RECAP": SIZE_RECAP,
    "FONTS": dict(FONTS),
}

_PALETTE_VARS = {
    "paper": "PAPER", "ink": "INK", "gray": "GRAY", "accent": "ACCENT",
    "ivory": "IVORY", "duo_black": "DUO_BLACK", "duo_white": "DUO_WHITE",
    "duo_mid": "DUO_MID",
}
_SAFE_VARS = {
    "sub_base": "SUB_BASE", "sub_clear": "SUB_CLEAR", "foot_y": "FOOT_Y",
    "margin_x": "MARGIN_X",
}
_SIZE_VARS = {
    "name": "SIZE_NAME", "note": "SIZE_NOTE", "spoken_subtitle": "SIZE_SPOKEN",
    "footer": "SIZE_FOOTER", "recap": "SIZE_RECAP",
}
_TYPE_VARS = {
    "full_title": "TYPE_FULL_TITLE", "question": "TYPE_QUESTION",
    "statement": "TYPE_STATEMENT", "closing": "TYPE_CLOSING",
    "closing_sub": "TYPE_CLOSING_SUB", "caption": "TYPE_CAPTION",
    "year": "TYPE_YEAR", "year_note": "TYPE_YEAR_NOTE",
    "formula": "TYPE_FORMULA", "formula_note": "TYPE_FORMULA_NOTE",
    "arrow_label": "TYPE_ARROW_LABEL", "quote": "TYPE_QUOTE",
    "title": "TYPE_TITLE", "title_sub": "TYPE_TITLE_SUB",
    "title_kicker": "TYPE_TITLE_KICKER", "title_second": "TYPE_TITLE_SECOND",
    "recap_index": "TYPE_RECAP_INDEX", "bars_label": "TYPE_BARS_LABEL",
    "curve_label": "TYPE_CURVE_LABEL", "particle_note": "TYPE_PARTICLE_NOTE",
    "fac_translation": "TYPE_FAC_TRANSLATION", "question_foot": "TYPE_QUESTION_FOOT",
}
_LAYOUT_VARS = {
    "title_y": "LAYOUT_TITLE_Y", "title_left_x": "LAYOUT_TITLE_LEFT_X",
    "label_min_y": "LAYOUT_LABEL_MIN_Y", "label_x": "LAYOUT_LABEL_X",
    "question_x": "LAYOUT_QUESTION_X", "question_y": "LAYOUT_QUESTION_Y",
    "statement_y": "LAYOUT_STATEMENT_Y", "closing_y": "LAYOUT_CLOSING_Y",
    "closing_sub_max_y": "LAYOUT_CLOSING_SUB_MAX_Y",
    "recap_x": "LAYOUT_RECAP_X", "recap_y": "LAYOUT_RECAP_Y",
    "recap_index_x": "LAYOUT_RECAP_INDEX_X", "recap_step": "LAYOUT_RECAP_STEP",
    "plate_right_x": "LAYOUT_PLATE_RIGHT_X",
    "plate_right_label_x": "LAYOUT_PLATE_RIGHT_LABEL_X",
    "plate_left_x": "LAYOUT_PLATE_LEFT_X",
    "plate_center_y_offset": "LAYOUT_PLATE_CENTER_Y_OFFSET",
    "clock_plate_x": "LAYOUT_CLOCK_PLATE_X",
    "clock_label_x": "LAYOUT_CLOCK_LABEL_X",
    "clock_label_y": "LAYOUT_CLOCK_LABEL_Y",
    "clock_year_y": "LAYOUT_CLOCK_YEAR_Y",
    "diptych_x": "LAYOUT_DIPTYCH_X",
    "collage_inset_x": "LAYOUT_COLLAGE_INSET_X",
    "medallion_x": "LAYOUT_MEDALLION_X", "medallion_y": "LAYOUT_MEDALLION_Y",
    "dossier_plate_x": "LAYOUT_DOSSIER_PLATE_X",
    "dossier_plate_y": "LAYOUT_DOSSIER_PLATE_Y",
    "boltzmann_plate_x": "LAYOUT_BOLTZMANN_PLATE_X",
    "boltzmann_plate_y": "LAYOUT_BOLTZMANN_PLATE_Y",
    "title_card_x": "LAYOUT_TITLE_CARD_X",
    "title_card_y": "LAYOUT_TITLE_CARD_Y",
    "title_card_second_y": "LAYOUT_TITLE_CARD_SECOND_Y",
    "arrow_x0": "LAYOUT_ARROW_X0", "arrow_y": "LAYOUT_ARROW_Y",
    "arrow_label_y": "LAYOUT_ARROW_LABEL_Y",
    "full_title_width": "LAYOUT_FULL_TITLE_WIDTH",
    "question_width": "LAYOUT_QUESTION_WIDTH",
    "statement_width": "LAYOUT_STATEMENT_WIDTH",
    "closing_width": "LAYOUT_CLOSING_WIDTH",
    "quote_width": "LAYOUT_QUOTE_WIDTH",
    "caption_width": "LAYOUT_CAPTION_WIDTH",
    "title_width": "LAYOUT_TITLE_WIDTH",
    "year_width": "LAYOUT_YEAR_WIDTH",
}
# Repor omissões em chamadas repetidas de apply_design (tal como SIZE_*).
_DESIGN_DEFAULTS.update({var: globals()[var] for var in
                         (*_TYPE_VARS.values(), *_LAYOUT_VARS.values())})


def _clear_design_caches():
    """Descarta tudo o que foi desenhado com a design anterior."""
    _font_cache.clear()
    _shadow_cache.clear()
    for cached in (text_layer, flat_paper, duotone_cached, duotone_width,
                   ghost_layer, arrow_background):
        cached.cache_clear()


def _font_path(value, kind):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"design.fonts.{kind}: caminho de fonte inválido {value!r}")
    p = Path(value).expanduser()
    if not p.is_absolute():
        candidates = (ROOT / p, ROOT / "build/fonts" / p)
        p = next((c for c in candidates if c.is_file()), candidates[-1])
    if not p.is_file():
        raise ValueError(
            f"design.fonts.{kind}: fonte {value!r} não encontrada "
            f"(procurada em build/fonts/ e na raiz do projecto)")
    return p


def apply_design(spec):
    """Aplica a secção `design:` do YAML antes de qualquer composição.

    Chaves ausentes usam os defaults do módulo; valores inválidos falham com
    mensagem explícita. O duotone (duo_black/duo_white/duo_mid) é opcional.
    `typography` e `layout` são mapas opcionais de inteiros: respectivamente
    tamanhos > 0 e coordenadas >= 0; chaves desconhecidas são um erro.
    """
    globals().update({k: (dict(v) if isinstance(v, dict) else v)
                      for k, v in _DESIGN_DEFAULTS.items()})

    design = spec.get("design") or {}
    if not isinstance(design, dict):
        raise ValueError("design: esperado um mapeamento")

    palette = design.get("palette") or {}
    for key, var in _PALETTE_VARS.items():
        if key in palette and palette[key] is not None:
            try:
                globals()[var] = rgb(palette[key])
            except ValueError as exc:
                raise ValueError(f"design.palette.{key}: {exc}") from exc

    fonts = design.get("fonts") or {}
    for kind, value in fonts.items():
        if kind not in FONTS:
            raise ValueError(
                f"design.fonts.{kind}: tipo desconhecido "
                f"(esperado um de {', '.join(sorted(FONTS))})")
        if value is not None:
            FONTS[kind] = _font_path(value, kind)

    for group, mapping in (("safe", _SAFE_VARS), ("sizes", _SIZE_VARS)):
        values = design.get(group) or {}
        for key, var in mapping.items():
            if key in values and values[key] is not None:
                try:
                    globals()[var] = int(values[key])
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        f"design.{group}.{key}: número inteiro inválido "
                        f"{values[key]!r}") from exc

    # Tipografia: inteiros positivos. Layout: coordenadas/comprimentos >= 0.
    for group, mapping, minimum in (("typography", _TYPE_VARS, 1),
                                    ("layout", _LAYOUT_VARS, 0)):
        values = design.get(group)
        if values is None:
            values = {}
        if not isinstance(values, dict):
            raise ValueError(f"design.{group}: esperado um mapeamento")
        unknown = sorted(set(values) - set(mapping))
        if unknown:
            raise ValueError(
                f"design.{group}.{unknown[0]}: chave desconhecida "
                f"(esperada uma de {', '.join(sorted(mapping))})")
        for key, var in mapping.items():
            if key not in values or values[key] is None:
                continue
            value = values[key]
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(
                    f"design.{group}.{key}: número inteiro inválido {value!r}")
            if value < minimum:
                qual = "positivo" if minimum else ">= 0"
                raise ValueError(
                    f"design.{group}.{key}: valor {value} deve ser {qual}")
            globals()[var] = value

    _clear_design_caches()


def font(size, kind="sans", weight=None):
    kind = _LEGACY_KIND.get(kind, kind)
    if kind == "display" and not weight:
        weight = "Regular"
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


def block_width(text, size, kind="sans", weight=None):
    f = font(size, kind, weight)
    return max(measure(line, f) for line in text.split("\n"))


def draw_tracked(d, xy, text, f, color, tracking=0):
    x, y = xy
    fill = color + (255,) if len(color) == 3 else color
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + tracking


@lru_cache(maxsize=1024)
def text_layer(text, size, kind="sans", color=INK, max_width=1400,
               align="left", line_height=1.22, tracking=0,
               uppercase=False, weight=None):
    kind = _LEGACY_KIND.get(kind, kind)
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


# ── fundo, grão ────────────────────────────────────────────────────────────
def make_paper(w, h, seed=7):
    """Branco quente quase liso: grão fino ±1,5 e gradiente vertical de 1 %."""
    rng = np.random.default_rng(seed)
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    arr = np.array(PAPER, dtype=np.float32)[None, None, :] + (fine * 1.5)[..., None]
    ramp = np.linspace(1.005, 0.995, h, dtype=np.float32)[:, None, None]
    arr *= ramp
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def make_vignette(w, h, strength=18):
    """Vinheta leve, só nas imagens full-bleed."""
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip((r - 0.58) * (strength * 2.4), 0, strength).astype(np.uint8)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = INK
    rgba[..., 3] = a
    return Image.fromarray(rgba, "RGBA")


def make_grain(size=512, seed=3):
    rng = np.random.default_rng(seed)
    v = rng.integers(0, 2, (size, size))
    a = rng.integers(0, 4, (size, size))
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., 0] = np.where(v, 255, 0)
    rgba[..., 1] = rgba[..., 0]
    rgba[..., 2] = rgba[..., 0]
    rgba[..., 3] = a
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
    """Duotone neutro; o parâmetro `cool` é mantido por compatibilidade."""
    im = load_asset(name).convert("RGB")
    if crop:
        x0, y0, x1, y1 = crop
        im = im.crop((int(x0 * im.width), int(y0 * im.height),
                      int(x1 * im.width), int(y1 * im.height)))
    g = ImageOps.grayscale(im)
    g = ImageOps.autocontrast(g, cutoff=0.4)
    g = ImageEnhance.Contrast(g).enhance(contrast)
    return ImageOps.colorize(g, black=DUO_BLACK, white=DUO_WHITE, mid=DUO_MID)


@lru_cache(maxsize=64)
def duotone_cached(name, crop=None, contrast=1.0, cool=False):
    """Duotone determinístico partilhado por todos os quadros/workers."""
    return duotone(name, crop, contrast, cool)


@lru_cache(maxsize=32)
def duotone_width(name, crop, width, contrast=1.0, cool=False):
    im = duotone_cached(name, crop, contrast, cool)
    return im.resize((width, max(1, int(im.height * width / im.width))),
                     Image.Resampling.LANCZOS)


@lru_cache(maxsize=4)
def ghost_layer(name):
    return duotone_cached(name).resize((W, H), Image.Resampling.LANCZOS)


@lru_cache(maxsize=4)
def arrow_background():
    bg = duotone_cached("clausius_quote.png",
                        crop=(0.512, 0.8775, 0.978, 0.958))
    s = 1600 / bg.width
    bg = bg.resize((1600, int(bg.height * s)), Image.Resampling.LANCZOS)
    return ImageEnhance.Brightness(bg).enhance(0.72).convert("RGBA")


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


# ── chapas e legenda de duas linhas ────────────────────────────────────────
def plate_image(name, crop=None, height=None, width=None, contrast=1.0,
                cool=False):
    im = duotone(name, crop, contrast, cool)
    if height:
        s = height / im.height
        im = im.resize((max(1, int(im.width * s)), height), Image.Resampling.LANCZOS)
    elif width:
        s = width / im.width
        im = im.resize((width, max(1, int(im.height * s))), Image.Resampling.LANCZOS)
    return im  # sem bordo, sem textura, sem sépia


_shadow_cache = {}


def plate_shadow(w, h, blur=24, alpha=38, dx=0, dy=10):
    key = (w, h, blur, alpha, dx, dy)
    if key not in _shadow_cache:
        pad = blur * 3
        layer = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rectangle(
            (pad + dx, pad + dy, pad + dx + w, pad + dy + h),
            fill=INK + (alpha,))
        _shadow_cache[key] = (layer.filter(ImageFilter.GaussianBlur(blur)), pad)
    return _shadow_cache[key]


def paste_plate(frame, plate, x, y, shadow=True):
    if shadow:
        sh, pad = plate_shadow(plate.width, plate.height)
        frame.alpha_composite(sh, (x - pad, y - pad))
    frame.alpha_composite(plate.convert("RGBA"), (x, y))


def caption_block(label, max_width=720, name_size=None, mode="dark"):
    """No máximo duas linhas: nome (display Medium) + nota (Inter)."""
    if name_size is None:
        name_size = SIZE_NAME
    light = mode == "light"
    c_name = IVORY if light else INK
    c_note = IVORY if light else GRAY
    name = label.get("name", "")
    note = label.get("note", "")
    spec = label.get("spec", False)
    size = name_size
    while size > 24 and measure(name, font(size, "display", "Medium")) > max_width:
        size -= 2
    nl = text_layer(name, size, "display", c_name, max_width,
                    weight="Medium") if name else None
    nt = text_layer(note, SIZE_NOTE, "sans_italic" if spec else "sans", c_note,
                    max_width, line_height=1.24) if note else None
    gap = 8 if nl is not None and nt is not None else 0
    width = max([p.width for p in (nl, nt) if p is not None] or [10])
    height = (3 + 15 + sum(p.height for p in (nl, nt) if p is not None)
              + gap + 6)
    layer = Image.new("RGBA", (int(width) + 12, int(height)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((0, 0, 28, 3), fill=ACCENT + (255,))
    y = 18
    if nl is not None:
        layer.alpha_composite(nl, (0, y))
        y += nl.height + gap
    if nt is not None:
        nx = 0
        if spec:
            diamond(d, 7, y + 12, 5, ACCENT)
            nx = 20
        layer.alpha_composite(nt, (nx, y))
    if not light:
        return layer
    pad = 12
    out = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad),
                    (0, 0, 0, 0))
    shadow = Image.new("RGBA", layer.size, INK + (0,))
    shadow.putalpha(layer.getchannel("A").point(lambda v: int(v * 0.75)))
    out.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)), (pad + 2, pad + 3))
    out.alpha_composite(layer, (pad, pad))
    return out


def caption_layer(text, size=None, color=GRAY, tracking=1, italic=False):
    if size is None:
        size = TYPE_CAPTION
    return text_layer(text, size, "sans_italic" if italic else "sans", color,
                      LAYOUT_CAPTION_WIDTH, tracking=tracking)


def paste_footer(frame, text, mode="dark", size=None, max_width=1650):
    """Uma única linha de crédito/licença, a ~55 % de opacidade, sem filete."""
    if size is None:
        size = SIZE_FOOTER
    if not text:
        return
    text = " ".join(str(text).split())
    color = IVORY if mode == "light" else GRAY
    alpha = 190 if mode == "light" else 140
    layer = text_layer(text, size, "sans", color, max_width)
    if mode == "light":
        halo = layer.copy()
        halo.putalpha(halo.getchannel("A").point(lambda v: int(v * 0.55)))
        frame.alpha_composite(halo.filter(ImageFilter.GaussianBlur(5)), (MARGIN_X, FOOT_Y))
    layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha / 255)))
    frame.alpha_composite(layer, (MARGIN_X, FOOT_Y))


def scene_of(t):
    cur = SCENES[0]
    for s in SCENES:
        if t >= s[0]:
            cur = s
    return cur


# ── legendas faladas ───────────────────────────────────────────────────────
def subtitle_layer(text, mode, spec=False):
    color = IVORY if mode == "light" else INK
    halo = INK if mode == "light" else IVORY
    f = font(SIZE_SPOKEN, "sans_italic" if spec else "sans")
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
    lh = int(SIZE_SPOKEN * 1.26)
    left = 26 if spec else 0
    lw = int(max(f.getlength(l) for l in lines)) + 40 + left
    lh_total = lh * len(lines) + 16
    txt = Image.new("RGBA", (lw, lh_total), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    for i, line in enumerate(lines):
        x = left + (lw - left - f.getlength(line)) / 2
        d.text((x, 8 + i * lh), line, font=f, fill=color + (255,))
    if spec:
        diamond(d, 9, 8 + lh // 2 - 2, 5)
    halo_l = Image.new("RGBA", (lw, lh_total), (0, 0, 0, 0))
    dh = ImageDraw.Draw(halo_l)
    for i, line in enumerate(lines):
        x = left + (lw - left - f.getlength(line)) / 2
        dh.text((x, 8 + i * lh), line, font=f, fill=halo + (255,))
    halo_l = halo_l.filter(ImageFilter.GaussianBlur(6))
    out = Image.new("RGBA", (lw, lh_total), (0, 0, 0, 0))
    out.alpha_composite(halo_l)
    out.alpha_composite(txt)
    return out


# ── elementos programáticos ────────────────────────────────────────────────
def draw_bars(frame, t, local, dur):
    d = ImageDraw.Draw(frame)
    x0, x1 = 250, 1670
    d.rectangle((x0, 300, x1, 470), fill=ACCENT + (255,))
    d.rectangle((x0, 620, x1, 790), fill=GRAY + (255,))
    for y, lab in ((300, "QUENTE"), (620, "FRIO")):
        lay = text_layer(lab, TYPE_BARS_LABEL, "sans", IVORY, 400, tracking=4,
                         uppercase=True, weight="Medium")
        frame.alpha_composite(lay, (x0 + 34, y + 26))
    u = eased(min(1.0, local / 2.2))
    ax = 960
    y_start, y_mid, y_end = 470, 545, 620
    d.line((ax, y_start, ax, y_start + (y_end - y_start) * u),
           fill=INK + (255,), width=3)
    if u > 0.98:
        d.polygon(((ax - 9, y_end - 14), (ax + 9, y_end - 14), (ax, y_end)),
                  fill=INK + (255,))
    if u > 0.7:
        v = (u - 0.7) / 0.3
        bx = ax + int(330 * eased(v))
        d.line((ax, y_mid, bx, y_mid), fill=ACCENT + (255,), width=4)
        if v > 0.98:
            d.polygon(((bx - 4, y_mid - 10), (bx - 4, y_mid + 10),
                       (bx + 12, y_mid)), fill=ACCENT + (255,))
            lay = text_layer("TRABALHO", TYPE_BARS_LABEL, "sans", ACCENT, 400, tracking=4,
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

    d.line((ox, oy + sy, ox + sx, oy + sy), fill=GRAY + (230,), width=2)
    d.line((ox, oy, ox, oy + sy), fill=GRAY + (230,), width=2)
    for lab, pos in (("V", (ox + sx + 20, oy + sy - 24)),
                     ("P", (ox - 2, oy - 36))):
        lay = text_layer(lab, TYPE_CURVE_LABEL, "sans", GRAY, 100, tracking=2,
                         uppercase=True, weight="Medium")
        frame.alpha_composite(lay, pos)
    pts = [P(p) for p in CURVE]
    fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(fill).polygon(pts, fill=ACCENT + (14,))
    frame.alpha_composite(fill)
    d.line(pts + [pts[0]], fill=GRAY + (90,), width=2)
    u = eased(min(1.0, local / 3.6))
    n = max(2, int(len(pts) * u))
    d.line(pts[:n], fill=ACCENT + (255,), width=6, joint="curve")
    if u < 1.0:
        x, y = pts[n - 1]
    else:
        phase = ((local - 3.6) / 7.5) % 1.0
        x, y = pts[int(phase * len(pts)) % len(pts)]
    d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=ACCENT + (255,))


def draw_particles(frame, local, dur, rng):
    d = ImageDraw.Draw(frame)
    n = 520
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
    xs = x0 + (x1 - x0) * u + 11 * np.sin(local * 1.7 + ph)
    ys = y0 + (y1 - y0) * u + 11 * np.cos(local * 1.3 + ph * 1.7)
    for i in range(n):
        c = ACCENT if col[i] == 0 else GRAY
        r = rad[i]
        d.ellipse((xs[i] - r, ys[i] - r, xs[i] + r, ys[i] + r),
                  fill=c + (235,))
    a = max(0.0, 1 - local / 1.8)
    if a > 0:
        d.line((960, 220, 960, 860), fill=GRAY + (int(150 * a),), width=3)
    if local > dur * 0.55:
        al = min(1.0, (local - dur * 0.55) / 1.0)
        lay = text_layer("a mistura não se desfaz", TYPE_PARTICLE_NOTE, "sans_italic", INK, 1200)
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
        frame.alpha_composite(lay, (250, 900))


def draw_arrow(frame, local, dur):
    bg = arrow_background()
    frame.alpha_composite(bg, ((W - bg.width) // 2, 190))
    d = ImageDraw.Draw(frame)
    u = eased(min(1.0, local / 2.6))
    x0, x1, y = LAYOUT_ARROW_X0, LAYOUT_ARROW_X0 + int(1320 * u), LAYOUT_ARROW_Y
    d.line((x0, y, x1, y), fill=ACCENT + (255,), width=4)
    if u > 0.97:
        d.polygon(((x1 - 18, y - 12), (x1 - 18, y + 12), (x1, y)),
                  fill=ACCENT + (255,))
    lay = text_layer("o sentido do tempo", TYPE_ARROW_LABEL, "sans_italic", INK, 1200)
    frame.alpha_composite(lay, ((W - lay.width) // 2, LAYOUT_ARROW_LABEL_Y))
    diamond(d, (W - lay.width) // 2 - 30, 744, 6)


def formula_block(formula, note):
    """Bloco tipográfico moderno, sem pedra escura."""
    f = font(TYPE_FORMULA, "display", "Medium")
    tw = f.getlength(formula)
    n = text_layer(note, TYPE_FORMULA_NOTE, "sans", GRAY, 500, tracking=1)
    out = Image.new("RGBA", (max(int(tw), n.width) + 8,
                             TYPE_FORMULA + 16 + n.height + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rectangle((0, 0, 28, 3), fill=ACCENT + (255,))
    d.text((0, 16), formula, font=f, fill=INK + (255,))
    out.alpha_composite(n, (0, TYPE_FORMULA + 20))
    return out


def year_counter(local, dur):
    if local < 1.45:
        return "13,8", "mil milhões de anos", INK
    return "1789", "a revolução", ACCENT


# ── transições (caminho único) ─────────────────────────────────────────────
@lru_cache(maxsize=1)
def flat_paper():
    return Image.new("RGB", (W, H), PAPER)


def zoom_frame(im, factor):
    if abs(factor - 1.0) < 1e-4:
        return im
    cw, ch = max(1, int(W / factor)), max(1, int(H / factor))
    x, y = (W - cw) // 2, (H - ch) // 2
    return im.crop((x, y, x + cw, y + ch)).resize((W, H), Image.Resampling.BILINEAR)


def transition_frame(prev, cur, a, kind):
    """Transição discreta entre dois planos; `a` já está suavizado (0→1)."""
    a = max(0.0, min(1.0, a))
    if kind == "cut":
        return cur if a >= 0.5 else prev
    if kind == "dissolve":
        return Image.blend(prev, cur, a)
    if kind == "paper":
        paper = flat_paper()
        return (Image.blend(prev, paper, a * 2) if a < 0.5 else
                Image.blend(paper, cur, (a - 0.5) * 2))
    if kind == "wipe":
        # margem suave de ~180 px; varredura da esquerda para a direita
        b = -180 + a * (W + 360)
        cols = np.clip((b - np.arange(W, dtype=np.float32)) / 180 * 255, 0, 255)
        mask = Image.fromarray(np.tile(cols.astype(np.uint8), (H, 1)), "L")
        return Image.composite(cur, prev, mask)
    if kind == "scale":
        out_prev = zoom_frame(prev, 1.0 + 0.02 * a)
        out_cur = zoom_frame(cur, 1.04 - 0.04 * a)
        return Image.blend(out_prev, out_cur, a)
    if kind == "blur":
        r = 6.0 * 4.0 * a * (1.0 - a)
        if r < 0.05:
            return Image.blend(prev, cur, a)
        return Image.blend(prev.filter(ImageFilter.GaussianBlur(r)),
                           cur.filter(ImageFilter.GaussianBlur(r)), a)
    return Image.blend(prev, cur, a)


# ── composição ─────────────────────────────────────────────────────────────
class Renderer:
    def __init__(self, timing_path=None):
        self.paper = make_paper(W, H)
        self.paper_rgba = self.paper.convert("RGBA")
        self.vignette = make_vignette(W, H)
        self.grain_tiles = [make_grain(512, seed=i) for i in range(8)]
        self.covers = {}
        self.plates = {}
        self.labels = {}
        self.subs = {}
        self.end_cache = {}
        self.lines = {}
        self.formulas = {}
        self._safe = {}
        # Por omissão lê o timing da voz rule-based; a variante neural (entregue)
        # passa --timing build/audio/timing_neural.json.
        tj = Path(timing_path) if timing_path else ROOT / "build/audio/timing.json"
        if tj.exists():
            data = json.loads(tj.read_text(encoding="utf-8"))
            for r in data["lines"]:
                r = dict(r)
                # O timing guarda os tempos do guião; a montagem desloca por OFFSET.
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

    def label(self, label, max_width=720, name_size=None, mode="dark", key=None):
        if name_size is None:
            name_size = SIZE_NAME
        key = key or (tuple(sorted(label.items())), max_width, name_size, mode)
        if key not in self.labels:
            self.labels[key] = caption_block(label, max_width, name_size, mode)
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
        """Limite inferior para chapas e legendas, acima da fala desenhada."""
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
        return self.paper_rgba.copy()

    def add_grain(self, frame, t):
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
        lab_a = (1.0 if shot["trans"] == "cut"
                 else eased(min(1.0, local / 0.7)))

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
                lay = text_layer(shot["title"], TYPE_FULL_TITLE, "sans_italic", IVORY,
                                 LAYOUT_FULL_TITLE_WIDTH,
                                 align=talign, line_height=1.3)
                ty = LAYOUT_TITLE_Y - lay.height // 2
                tx = LAYOUT_TITLE_LEFT_X if talign == "left" else (W - lay.width) // 2
                halo = lay.copy().filter(ImageFilter.GaussianBlur(8))
                frame.alpha_composite(halo, (tx, ty))
                frame.alpha_composite(lay, (tx, ty))
                if spec:
                    diamond(ImageDraw.Draw(frame), tx - 30, ty + 20, 6)
            if shot.get("label"):
                mode = "light" if shot.get("label_light") else "dark"
                lb = self.label(shot["label"], 620, SIZE_NAME, mode)
                ly = max(LAYOUT_LABEL_MIN_Y, safe - lb.height - 18)
                paste_soft(frame, lb, MARGIN_X, ly, lab_a)
            footer = shot.get("foot", "")
            paste_footer(frame, footer, "light")

        elif kind == "plate":
            lay = shot["layout"]
            ph = min(900, int(shot.get("plate_h", 780) * 1.10),
                     max(360, safe - 150))
            pl = self.plate(shot["asset"], shot.get("crop"),
                            height=ph, cool=shot.get("cool", False))
            if lay == "plate-right":
                px, py = LAYOUT_PLATE_RIGHT_X, max(80, (H - pl.height) // 2 - 10)
                lb = self.label(shot["label"], 760, SIZE_NAME)
                lx, ly = LAYOUT_PLATE_RIGHT_LABEL_X, py + (pl.height - lb.height) // 2
            elif lay == "plate-left":
                px, py = LAYOUT_PLATE_LEFT_X, max(80, (H - pl.height) // 2 - 10)
                lb = self.label(shot["label"], 700, SIZE_NAME)
                lx, ly = px + pl.width + 100, py + (pl.height - lb.height) // 2
            else:  # center
                px, py = (W - pl.width) // 2, max(60, (H - pl.height) // 2 - LAYOUT_PLATE_CENTER_Y_OFFSET)
                lb = self.label(shot["label"], 1100, SIZE_NAME)
                lx, ly = (W - lb.width) // 2, min(safe - lb.height - 8,
                                                  py + pl.height + 30)
            dx = int(4 * math.sin(t * 0.31))
            dy = int(2 * math.sin(t * 0.24 + 1))
            paste_plate(frame, pl, px + dx, py + dy)
            paste_soft(frame, lb, lx, ly, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "clock":
            ph = min(shot.get("plate_h", 820), max(360, safe - 160))
            pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
            px, py = LAYOUT_CLOCK_PLATE_X, max(90, (H - pl.height) // 2 - 20)
            paste_plate(frame, pl, px, py)
            lb = self.label(shot["label"], 620, SIZE_NAME)
            paste_soft(frame, lb, LAYOUT_CLOCK_LABEL_X, LAYOUT_CLOCK_LABEL_Y, lab_a)
            big_b, small_b, col_b = year_counter(local, dur)
            bl = text_layer(big_b, TYPE_YEAR, "display", col_b, LAYOUT_YEAR_WIDTH,
                            align="left", weight="Medium")
            paste_soft(frame, bl, LAYOUT_CLOCK_LABEL_X, LAYOUT_CLOCK_YEAR_Y, lab_a)
            sl = text_layer(small_b, TYPE_YEAR_NOTE, "sans", GRAY, 600, tracking=3,
                            uppercase=True, weight="Medium")
            paste_soft(frame, sl, LAYOUT_CLOCK_LABEL_X,
                       LAYOUT_CLOCK_YEAR_Y + bl.height + 12, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "diptych":
            left, right = shot["left"], shot["right"]
            pl = self.plate(left["asset"], left.get("crop"), width=800)
            pr = self.plate(right["asset"], right.get("crop"), width=800)
            y = 168 + int(3 * math.sin(t * 0.27))
            paste_plate(frame, pl, LAYOUT_DIPTYCH_X, y)
            paste_plate(frame, pr, 990, y)
            paste_soft(frame, caption_layer(left["caption"], TYPE_CAPTION, GRAY, 2, True),
                       LAYOUT_DIPTYCH_X, y + pl.height + 18, lab_a)
            paste_soft(frame, caption_layer(right["caption"], TYPE_CAPTION, GRAY, 2, True),
                       990, y + pr.height + 18, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "collage":
            ph = min(880, max(400, safe - 180))
            pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
            px, py = 1090, 100
            paste_plate(frame, pl, px, py)
            ins = shot["inset"]
            pi = self.plate(ins["asset"], ins.get("crop"),
                            height=ins.get("height", 360))
            iy = 110
            paste_plate(frame, pi, LAYOUT_COLLAGE_INSET_X, iy)
            y = iy + pi.height + 30
            ins2 = shot.get("inset2")
            if ins2:
                p2 = self.plate(ins2["asset"], ins2.get("crop"),
                                height=ins2.get("height", 110))
                paste_plate(frame, p2, LAYOUT_COLLAGE_INSET_X, y)
                y += p2.height + 30
            lb = self.label(shot["label"], 760, SIZE_NAME)
            paste_soft(frame, lb, LAYOUT_COLLAGE_INSET_X, y, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "medallion":
            im = duotone_cached(shot["asset"], shot.get("crop"))
            h = min(shot.get("medallion_h", 560), max(320, safe - 320))
            im = im.resize((int(im.width * h / im.height), h),
                           Image.Resampling.LANCZOS)
            mx, my = LAYOUT_MEDALLION_X, LAYOUT_MEDALLION_Y
            paste_plate(frame, im, mx, my)
            d = ImageDraw.Draw(frame)
            d.rectangle((mx, my - 22, mx + 28, my - 19), fill=ACCENT + (255,))
            lb = self.label(shot["label"], 820, SIZE_NAME)
            paste_soft(frame, lb, LAYOUT_LABEL_X, 300, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "quote":
            width = 1500 if shot["asset"].startswith("carnot") else (
                1600 if shot["asset"].startswith("clausius") else 1400)
            im = duotone_width(shot["asset"], shot.get("crop"), width)
            hi_a = eased(min(1.0, local / 1.3))
            if shot.get("highlight"):
                hx0, hy0, hx1, hy1 = shot["highlight"]
                mask = Image.new("L", im.size, 255)
                ImageDraw.Draw(mask).rectangle(
                    (int(hx0 * im.width), int(hy0 * im.height),
                     int(hx1 * im.width), int(hy1 * im.height)), fill=0)
                mask = mask.filter(ImageFilter.GaussianBlur(16))
                dim = Image.new("RGBA", im.size, GRAY + (0,))
                dim.putalpha(Image.eval(
                    mask, lambda v: int(v * (42 + 34 * hi_a) / 255)))
                im = im.convert("RGBA")
                im.alpha_composite(dim)
            else:
                im = im.convert("RGBA")
            px, py = (W - im.width) // 2, shot.get("plate_y", 90)
            paste_plate(frame, im, px, py, shadow=False)
            q = text_layer(shot["quote"], TYPE_QUOTE, "sans_italic", INK, LAYOUT_QUOTE_WIDTH,
                           align="center", line_height=1.3)
            qy = min(safe - q.height - 8, py + im.height + 40)
            paste_soft(frame, q, (W - q.width) // 2, qy, lab_a)
            paste_footer(frame, " · ".join(
                v for v in (shot.get("caption"), shot.get("foot")) if v), "dark")

        elif kind == "macro":
            im = duotone_width(shot["asset"], shot.get("crop"), 1500).convert("RGBA")
            px, py = (W - im.width) // 2, 150
            paste_plate(frame, im, px, py)
            paste_soft(frame, caption_layer(shot["caption"], TYPE_CAPTION, GRAY, 1),
                       px, py + im.height + 16, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "bars":
            draw_bars(frame, t, local, dur)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "curve":
            draw_curve(frame, local, dur)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "particles":
            draw_particles(frame, local, dur, None)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "arrow":
            draw_arrow(frame, local, dur)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "boltzmann":
            ph = min(780, max(420, safe - 220))
            pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
            px, py = LAYOUT_BOLTZMANN_PLATE_X, LAYOUT_BOLTZMANN_PLATE_Y
            paste_plate(frame, pl, px, py)
            lb = self.label(shot["label"], 760, SIZE_NAME)
            ly = 150
            paste_soft(frame, lb, LAYOUT_LABEL_X, ly, lab_a)
            if shot.get("fac"):
                fac = self.plate(shot["fac"], shot.get("fac_crop"), width=760)
                fy = int(ly + lb.height + 24)
                if fy + fac.height + 100 > safe:
                    sc = max(0.4, (safe - fy - 100) / fac.height)
                    fac = fac.resize((int(fac.width * sc), int(fac.height * sc)),
                                     Image.Resampling.LANCZOS)
                paste_plate(frame, fac, 150, fy)
                tr = text_layer(shot.get("fac_translation", ""), TYPE_FAC_TRANSLATION, "sans_italic",
                                INK, 760, line_height=1.25)
                paste_soft(frame, tr, 150,
                           min(safe - tr.height - 6, fy + fac.height + 24), lab_a)
            key = (shot["formula"], shot["formula_note"])
            if key not in self.formulas:
                self.formulas[key] = formula_block(*key)
            fb = self.formulas[key]
            fy = min(safe - fb.height - 8, py + pl.height + 34)
            paste_soft(frame, fb, px, fy, lab_a)
            paste_footer(frame, shot.get("foot"), "dark")

        elif kind == "dossier":
            frame = self.dossier_card(shot, t, local, dur, lab_a, safe)

        elif kind == "title":
            frame = self.title_card(shot, t, local, dur)

        elif kind == "recap":
            frame = self.recap_card(shot, t, local, dur)

        elif kind == "question":
            frame = self.question_card(shot, t, local, dur)

        elif kind == "statement":
            frame = self.statement_card(shot, t, local, dur)

        elif kind == "closing":
            frame = self.closing_card(shot, t, local, dur)

        return frame.convert("RGB")

    def dossier_card(self, shot, t, local, dur, lab_a=1.0, safe=920):
        """Retrato à direita, legenda à esquerda, fac-símile e tradução própria."""
        frame = self.paper_frame(t)
        ph = min(shot.get("plate_h", 540), max(360, safe - 280))
        pl = self.plate(shot["asset"], shot.get("crop"), height=ph)
        px, py = LAYOUT_DOSSIER_PLATE_X, LAYOUT_DOSSIER_PLATE_Y
        paste_plate(frame, pl, px, py)
        lb = self.label(shot["label"], 760, SIZE_NAME)
        ly = 140
        paste_soft(frame, lb, LAYOUT_LABEL_X, ly, lab_a)
        fac = self.plate(shot["fac"], shot.get("fac_crop"), width=880)
        fy = ly + lb.height + 26
        if fy + fac.height + 90 > safe:
            sc = max(0.4, (safe - fy - 90) / fac.height)
            fac = fac.resize((int(fac.width * sc), int(fac.height * sc)),
                             Image.Resampling.LANCZOS)
        paste_plate(frame, fac, 150, fy)
        tr = text_layer(shot.get("fac_translation", ""), TYPE_FAC_TRANSLATION, "sans_italic", INK,
                        880, line_height=1.25)
        ty = fy + fac.height + 28
        paste_soft(frame, tr, 150, min(safe - tr.height - 6, ty), lab_a)
        paste_footer(frame, shot.get("foot"), "dark")
        return frame

    def title_card(self, shot, t, local, dur):
        frame = self.paper_frame(t)
        if shot.get("ghost"):
            g = ghost_layer(shot["ghost"]).convert("RGBA")
            g.putalpha(g.getchannel("A").point(lambda v: int(v * 0.10)))
            frame.alpha_composite(g)
        d = ImageDraw.Draw(frame)
        tsize = shot.get("title_size", TYPE_TITLE)
        weight = "Regular" if shot.get("second") else "Medium"
        title = text_layer(shot["title"], tsize, "display", INK, LAYOUT_TITLE_WIDTH,
                           tracking=1, weight=weight)
        sub = (text_layer(shot["subtitle"], TYPE_TITLE_SUB, "sans", GRAY, 1500)
               if shot.get("subtitle") else None)
        kick = (text_layer(shot["kicker"], TYPE_TITLE_KICKER, "sans", GRAY, 800, tracking=4,
                           uppercase=True, weight="Medium")
                if shot.get("kicker") else None)
        a = min(1.0, local / 0.45)
        # Nas entradas com transição, o texto espera a varredura/zoom: evita
        # que o título se sobreponha à legenda do plano anterior.
        if shot["trans"] != "cut":
            a *= min(1.0, max(0.0, (local - shot["trans_dur"] * 0.45) / 0.35))
        x, ty = LAYOUT_TITLE_CARD_X, (LAYOUT_TITLE_CARD_SECOND_Y
                                      if shot.get("second") else LAYOUT_TITLE_CARD_Y)
        d.rectangle((x, ty - 30, x + 28, ty - 27),
                    fill=ACCENT + (int(255 * a),))
        if kick is not None:
            paste_soft(frame, kick, x, ty - 74, a)
        paste_soft(frame, title, x, ty, a)
        if sub is not None:
            paste_soft(frame, sub, x, ty + title.height + 28, a)
        if shot.get("spec") and not shot.get("second"):
            diamond(d, x + 4, ty - 52, 5, ACCENT + (int(210 * a),))
        if shot.get("second"):
            a2 = max(0.0, min(1.0, (local - 3.0) / 0.8))
            q2 = text_layer(shot["second"], TYPE_TITLE_SECOND, "sans_italic", INK, 1400,
                            weight="Light Italic")
            paste_soft(frame, q2, x, ty + title.height + 76, a2)
            if a2 > 0:
                diamond(d, x + 6, ty + title.height + 58, 5,
                        ACCENT + (int(200 * a2),))
        return frame

    def recap_card(self, shot, t, local, dur):
        frame = self.paper_frame(t)
        d = ImageDraw.Draw(frame)
        lines = [
            "Da máquina a vapor aos limites da matéria.",
            "A termodinâmica mostra o que é possível — e o que não é.",
            "O mesmo perguntamos à informação e às ideias.",
        ]
        y = LAYOUT_RECAP_Y
        for i, text in enumerate(lines):
            num = text_layer(f"{i+1:02d}", TYPE_RECAP_INDEX, "sans", GRAY, 70,
                             weight="Medium")
            paste_soft(frame, num, LAYOUT_RECAP_INDEX_X, y + 12, 0.9)
            lay = text_layer(text, SIZE_RECAP, "display", INK, 1500, line_height=1.2,
                             weight="Regular")
            a = 0.16
            if i + 1 < shot["line"]:
                a = 0.35
            elif i + 1 == shot["line"]:
                ll = self.line_local(shot, local, lead=0.0)
                a = max(0.16, min(1.0, ll / 0.7))
            paste_soft(frame, lay, LAYOUT_RECAP_X, y, a)
            if i + 1 == shot["line"]:
                d.rectangle((196, y + 10, 199, y + 10 + min(56, lay.height)),
                            fill=ACCENT + (int(255 * max(0.2, a)),))
            y += LAYOUT_RECAP_STEP
        return frame

    def question_card(self, shot, t, local, dur):
        frame = self.paper_frame(t)
        d = ImageDraw.Draw(frame)
        ll = self.line_local(shot, local, lead=0.0)
        a = min(1.0, max(0.0, ll / 0.8))
        if shot["trans"] != "cut":
            a *= min(1.0, max(0.0, (local - shot["trans_dur"] * 0.85) / 0.25))
        lay = text_layer(shot["text"], TYPE_QUESTION, "sans_italic", INK,
                         LAYOUT_QUESTION_WIDTH, line_height=1.22,
                         weight="Light Italic")
        paste_soft(frame, lay, LAYOUT_QUESTION_X, LAYOUT_QUESTION_Y, a)
        diamond(d, 144, 316, 6, ACCENT + (int(210 * a),))
        if shot.get("foot"):
            paste_footer(frame, shot["foot"], "dark", size=TYPE_QUESTION_FOOT)
        return frame

    def statement_card(self, shot, t, local, dur):
        frame = self.paper_frame(t)
        d = ImageDraw.Draw(frame)
        ll = self.line_local(shot, local, lead=0.0)
        a = min(1.0, max(0.0, ll / 0.9))
        lay = text_layer(shot["text"], TYPE_STATEMENT, "sans_italic", INK,
                         LAYOUT_STATEMENT_WIDTH, align="center", line_height=1.25,
                         weight="Light Italic")
        paste_soft(frame, lay, (W - lay.width) // 2, LAYOUT_STATEMENT_Y, a)
        diamond(d, W // 2, 368, 6, ACCENT + (int(200 * a),))
        return frame

    def closing_card(self, shot, t, local, dur):
        frame = self.paper_frame(t)
        d = ImageDraw.Draw(frame)
        ll = self.line_local(shot, local, lead=0.0)
        a = min(1.0, max(0.0, ll / 1.0))
        lay = text_layer(shot["text"], TYPE_CLOSING, "display", INK,
                         LAYOUT_CLOSING_WIDTH, align="center", line_height=1.18,
                         weight="Medium")
        ty = LAYOUT_CLOSING_Y
        d.rectangle((W // 2 - 14, ty - 32, W // 2 + 14, ty - 29),
                    fill=ACCENT + (int(255 * a),))
        paste_soft(frame, lay, (W - lay.width) // 2, ty, a)
        sub = shot.get("subtitle")
        if sub:
            sl = text_layer(sub, TYPE_CLOSING_SUB, "sans", GRAY, 1500, align="center",
                            line_height=1.25)
            paste_soft(frame, sl, (W - sl.width) // 2,
                       min(ty + lay.height + 36,
                           LAYOUT_CLOSING_SUB_MAX_Y - sl.height), a)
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


def transition_at(r, shot, t):
    """Aplica a transição de entrada, se houver; usada nos dois caminhos."""
    if shot["trans"] == "cut" or t >= shot["start"] + shot["trans_dur"]:
        return None
    p = prev_shot(shot)
    if p is None:
        return None
    a = eased((t - shot["start"]) / shot["trans_dur"])
    return transition_frame(r.end_frame(p), r.compose(shot, t), a,
                            shot["trans"])


def add_spoken_subtitle(r, frame, shot, t):
    sub = r.subtitle_at(t)
    if not (sub and shot.get("sub") in ("light", "dark")):
        return frame
    lay = r.sub(sub["text"], shot["sub"], sub["id"] in SPEC_LINES)
    a = min(1.0, (t - (sub["start"] - 0.15)) / 0.3,
            ((sub["end"] + 0.45) - t) / 0.3)
    lay = lay.copy()
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * max(0, a))))
    frame.alpha_composite(lay, ((W - lay.width) // 2, SUB_BASE - lay.height))
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=0)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--start-frame", type=int, default=-1,
                    help="frame inicial exacto (uso interno do render paralelo)")
    ap.add_argument("--frames", type=int, default=-1,
                    help="número exacto de frames (uso interno)")
    ap.add_argument("--stills", type=str, default="")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--out", type=str, default="build/animatic_v06.mp4")
    ap.add_argument("--timing", type=str, default="build/audio/timing.json",
                    help="ficheiro de falas/legendas (ex.: "
                         "build/audio/timing_neural.json)")
    ap.add_argument("--spec", type=str, default="",
                    help="YAML do demo-engine; sem ele, timeline.py é a fonte")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", type=str, default="medium")
    ap.add_argument("--hw", action="store_true",
                    help="codificar H.264 por hardware (VAAPI, /dev/dri/renderD128)")
    ap.add_argument("--review", action="store_true")
    args = ap.parse_args()

    if args.spec:
        # O YAML declara o conteúdo; o motor produz a mesma estrutura SHOTS.
        from demo import load_spec, shots_from_spec
        spec = load_spec(args.spec)
        # A design tem de ser aplicada antes de qualquer Renderer/composição.
        apply_design(spec)
        globals()["SHOTS"] = shots_from_spec(spec)
        globals()["OFFSET"] = float(spec["demo"]["offset"])
        globals()["TOTAL"] = float(spec["demo"]["duration"])
        # As flags das falas e o fps passam a vir da spec, tal como o conteúdo;
        # sem --spec, mantêm-se os valores importados de timeline.py.
        rows = spec.get("script") or []
        globals()["NO_SUB"] = {r["id"] for r in rows if r.get("no_sub")}
        globals()["SPEC_LINES"] = {r["id"] for r in rows if r.get("spec")}
        fps = int(spec["demo"]["video"]["fps"])
        if fps <= 0:
            raise ValueError(f"demo.video.fps: valor inválido {fps} (deve ser > 0)")
        globals()["FPS"] = fps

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
            frame = transition_at(r, shot, t)
            if frame is None:
                frame = r.compose(shot, t)
            frame = r.add_grain(frame.convert("RGBA"), t)
            frame = add_spoken_subtitle(r, frame, shot, t)
            p = outdir / f"t{t:06.1f}.jpg"
            frame.convert("RGB").save(p, quality=92)
            print("still", p.relative_to(ROOT))
        return

    duration = args.seconds or TOTAL
    total = args.frames if args.frames >= 0 else int(duration * FPS)
    first = args.start_frame if args.start_frame >= 0 else int(args.start * FPS)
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
        frame = transition_at(r, shot, t)
        if frame is None:
            frame = r.compose(shot, t)
        frame = r.add_grain(frame.convert("RGBA"), t)
        frame = add_spoken_subtitle(r, frame, shot, t)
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
