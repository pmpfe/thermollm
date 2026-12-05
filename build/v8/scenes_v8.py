"""Cenas Skia GPU + SkSL radicalmente redesenhadas — TermoLLM v8 («Conquistar o tempo»).

Cada cena tem arquitectura visual própria (título no topo em posições alternadas,
texto dinâmico com linha vazia entre parágrafos, e uma imagem/diagrama em foco de
cada vez em vez de grelhas tipo mostruário).
"""

from __future__ import annotations

import math
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageOps
import skia

from shaders_v8 import draw_shader_rect

ROOT = Path(__file__).resolve().parents[2]
W, H = 1920, 1080

COSMOS_BG = (13, 16, 22)
CHARCOAL_BG = (21, 20, 18)
SLATE_BG = (16, 19, 26)
IVORY = (242, 237, 228)
BODY_INK = (232, 226, 215)
MUTED = (167, 159, 147)
ACCENT = (224, 90, 54)
GOLD = (205, 164, 95)
COLD = (118, 168, 212)


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease(x: float) -> float:
    t = clamp01(x)
    return t * t * (3.0 - 2.0 * t)


def seg_alpha(local: float, t0: float, t1: float, dur: float,
              fi: float = 0.48, fo: float = 0.45) -> float:
    """Alpha limpo para imagem/elemento individual em foco."""
    a_in = ease((local - t0) / max(0.05, fi))
    if t1 >= dur - 0.15:
        a_out = ease((dur - local) / max(0.05, fo))
    else:
        a_out = ease((t1 - local) / max(0.05, fo))
    return min(a_in, a_out)


def skcol(rgb: tuple[int, int, int], alpha: float = 1.0) -> int:
    a = max(0, min(255, int(round(clamp01(alpha) * 255))))
    return skia.ColorSetARGB(a, rgb[0], rgb[1], rgb[2])


def draw_rule(canvas: skia.Canvas, x0: float, y0: float, x1: float, y1: float,
              color: tuple[int, int, int], width: float = 2.0, alpha: float = 1.0) -> None:
    if alpha <= 0.004:
        return
    p = skia.Paint(Color=skcol(color, alpha), Style=skia.Paint.kStroke_Style,
                   StrokeWidth=width, StrokeCap=skia.Paint.kRound_Cap, AntiAlias=True)
    canvas.drawLine(x0, y0, x1, y1, p)


def draw_diamond(canvas: skia.Canvas, cx: float, cy: float, r: float,
                 color: tuple[int, int, int], alpha: float = 1.0) -> None:
    if alpha <= 0.004:
        return
    path = skia.Path()
    path.moveTo(cx, cy - r)
    path.lineTo(cx + r, cy)
    path.lineTo(cx, cy + r)
    path.lineTo(cx - r, cy)
    path.close()
    canvas.drawPath(path, skia.Paint(Color=skcol(color, alpha), AntiAlias=True))


class TypeBank:
    def __init__(self) -> None:
        fdir = ROOT / "build/fonts"
        self.tf = {
            "display": skia.Typeface.MakeFromFile(str(fdir / "SpaceGrotesk.ttf")),
            "sans": skia.Typeface.MakeFromFile(str(fdir / "Inter.ttf")),
            "sans_italic": skia.Typeface.MakeFromFile(str(fdir / "Inter-Italic.ttf")),
            "serif": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond.ttf")),
            "serif_italic": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond-Italic.ttf")),
            "serif_bold": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond-SemiBold.ttf")),
        }
        self._fonts: dict[tuple[str, float], skia.Font] = {}
        self._wrap_cache: dict[tuple[str, str, float, float, float], list[str]] = {}

    def font(self, kind: str, size: float) -> skia.Font:
        key = (kind, round(size, 1))
        if key not in self._fonts:
            f = skia.Font(self.tf[kind], size)
            f.setSubpixel(True)
            f.setEdging(skia.Font.Edging.kAntiAlias)
            self._fonts[key] = f
        return self._fonts[key]

    def measure(self, text: str, kind: str, size: float, tracking: float = 0.0) -> float:
        f = self.font(kind, size)
        w = f.measureText(text)
        if tracking and len(text) > 1:
            w += tracking * (len(text) - 1)
        return float(w)

    def wrap(self, text: str, kind: str, size: float, max_width: float,
             tracking: float = 0.0) -> list[str]:
        """Quebra parágrafos inserindo SEMPRE pelo menos uma linha vazia entre parágrafos."""
        key = (text, kind, round(size, 1), round(max_width, 1), round(tracking, 2))
        if key in self._wrap_cache:
            return self._wrap_cache[key]
        out: list[str] = []
        paras = [p.strip() for p in text.split("\n") if p.strip()]
        for pi, para in enumerate(paras):
            if pi > 0:
                out.append("")  # linha vazia explícita entre parágrafos
            words = para.split(" ")
            cur = ""
            for w in words:
                cand = f"{cur} {w}".strip()
                if cur and self.measure(cand, kind, size, tracking) > max_width:
                    out.append(cur)
                    cur = w
                else:
                    cur = cand
            if cur:
                out.append(cur)
        self._wrap_cache[key] = out
        return out

    def draw_line(self, canvas: skia.Canvas, text: str, x: float, y: float,
                  kind: str, size: float, color: tuple[int, int, int],
                  alpha: float = 1.0, align: str = "left",
                  tracking: float = 0.0, shadow: bool = True) -> None:
        if alpha <= 0.004 or not text:
            return
        f = self.font(kind, size)
        w = self.measure(text, kind, size, tracking)
        x0 = x - w * 0.5 if align == "center" else (x - w if align == "right" else x)
        if shadow:
            sp = skia.Paint(Color=skcol((0, 0, 0), 0.65 * alpha), AntiAlias=True)
            self._emit(canvas, text, x0 + 1.5, y + 2.5, f, sp, tracking)
        p = skia.Paint(Color=skcol(color, alpha), AntiAlias=True)
        self._emit(canvas, text, x0, y, f, p, tracking)

    @staticmethod
    def _emit(canvas: skia.Canvas, text: str, x: float, y: float,
              font: skia.Font, paint: skia.Paint, tracking: float) -> None:
        if abs(tracking) < 0.05:
            canvas.drawString(text, x, y, font, paint)
        else:
            cx = x
            for ch in text:
                canvas.drawString(ch, cx, y, font, paint)
                cx += font.measureText(ch) + tracking

    def draw_block(self, canvas: skia.Canvas, text: str, x: float, y: float,
                   kind: str, size: float, color: tuple[int, int, int],
                   max_width: float, alpha: float = 1.0, align: str = "left",
                   line_height: float = 1.34, tracking: float = 0.0,
                   shadow: bool = True, scrim: bool = False) -> float:
        lines = self.wrap(text, kind, size, max_width, tracking)
        step = size * line_height
        tot_h = len(lines) * step
        if scrim and alpha > 0.04 and lines:
            w_max = max((self.measure(ln, kind, size, tracking) for ln in lines if ln), default=200.0)
            pad_x, pad_y = 26.0, 22.0
            rx = x - w_max * 0.5 - pad_x if align == "center" else (x - w_max - pad_x if align == "right" else x - pad_x)
            ry = y - size - pad_y * 0.6
            rrect = skia.RRect.MakeRectXY(
                skia.Rect.MakeXYWH(rx, ry, w_max + 2 * pad_x, tot_h + pad_y * 1.1), 10, 10
            )
            canvas.drawRRect(rrect, skia.Paint(Color=skcol((10, 12, 17), 0.72 * alpha), AntiAlias=True))

        for i, ln in enumerate(lines):
            if ln:
                self.draw_line(canvas, ln, x, y + i * step, kind, size, color,
                               alpha=alpha, align=align, tracking=tracking, shadow=shadow)
        return tot_h


def _pil_to_skia(im: Image.Image) -> tuple[skia.Image, np.ndarray]:
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.uint8).copy()
    a = arr[..., 3:4].astype(np.float32) / 255.0
    arr[..., :3] = (arr[..., :3].astype(np.float32) * a).astype(np.uint8)
    s_img = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)
    return s_img, arr


class AssetBank:
    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], tuple[skia.Image, np.ndarray]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _find(name: str) -> Path:
        for sub in ("raw/v8", "raw", "derived/v8", "derived", ""):
            p = ROOT / "assets" / sub / name if sub else ROOT / "assets" / name
            if p.is_file():
                return p
        raise FileNotFoundError(f"Asset v8 não encontrado: {name}")

    def get(self, name: str, mode: str = "natural") -> skia.Image:
        key = (name, mode)
        with self._lock:
            cached = self._cache.get(key)
        if cached is not None:
            return cached[0]
        im = Image.open(self._find(name))
        if max(im.size) > 1400:
            s = 1400.0 / max(im.size)
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))),
                           Image.Resampling.LANCZOS)
        if mode == "warm_plate":
            g = ImageOps.grayscale(im.convert("RGB"))
            g = ImageOps.autocontrast(g, cutoff=0.35)
            g = ImageEnhance.Contrast(g).enhance(1.06)
            im = ImageOps.colorize(g, black=(18, 17, 15), mid=(132, 122, 108),
                                   white=(236, 229, 214)).convert("RGBA")
        elif mode == "sig_light":
            rgba_orig = np.asarray(im.convert("RGBA"), dtype=np.float32)
            # Se já tiver canal alfa transparente, usa a opacidade da tinta escura; caso contrário extrai do fundo claro
            a_orig = rgba_orig[..., 3] / 255.0
            lum = 0.299 * rgba_orig[..., 0] + 0.587 * rgba_orig[..., 1] + 0.114 * rgba_orig[..., 2]
            if float(np.min(a_orig)) < 0.9:
                # Tinta escura sobre fundo transparente
                alpha_mask = np.clip(a_orig * (255.0 - lum * 0.45), 0.0, 255.0).astype(np.uint8)
            else:
                alpha_mask = np.clip((225.0 - lum) * (255.0 / 150.0), 0.0, 255.0).astype(np.uint8)
            rgba = np.zeros((lum.shape[0], lum.shape[1], 4), dtype=np.uint8)
            rgba[..., 0] = 242
            rgba[..., 1] = 235
            rgba[..., 2] = 222
            rgba[..., 3] = alpha_mask
            im = Image.fromarray(rgba, mode="RGBA")
        res = _pil_to_skia(im)
        with self._lock:
            if key not in self._cache:
                self._cache[key] = res
            return self._cache[key][0]


def draw_hero(canvas: skia.Canvas, img: skia.Image,
              cx: float, cy: float, max_w: float, max_h: float,
              alpha: float = 1.0, zoom: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0,
              rot_deg: float = 0.0, crop: tuple[float, float, float, float] | None = None,
              wipe: float = 1.0, wipe_dir: str = "lr", circle_mask: bool = False,
              border_col: tuple[int, int, int] = GOLD,
              highlight: tuple[float, float, float, float] | None = None,
              hi_alpha: float = 0.0) -> tuple[float, float, float, float]:
    """Desenha imagem em destaque único com proporção 1:1, rotação, pan e transição (wipe/iris)."""
    if alpha <= 0.005 or wipe <= 0.005:
        return (cx, cy, 0.0, 0.0)
    iw, ih = float(img.width()), float(img.height())
    sx0, sy0, sw, sh = (0.0, 0.0, iw, ih) if crop is None else (
        crop[0] * iw, crop[1] * ih, (crop[2] - crop[0]) * iw, (crop[3] - crop[1]) * ih
    )
    scale = min(max_w / sw, max_h / sh)
    dw, dh = sw * scale, sh * scale
    x0, y0 = cx - dw * 0.5, cy - dh * 0.5
    rect = skia.Rect.MakeXYWH(x0, y0, dw, dh)

    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    canvas.save()
    if circle_mask:
        rad = min(dw, dh) * 0.5 * ease(wipe)
        clip = skia.Path()
        clip.addCircle(cx, cy, max(1.0, rad))
        canvas.clipPath(clip, doAntiAlias=True)
    else:
        w_e = ease(wipe)
        if wipe_dir == "lr":
            wrect = skia.Rect.MakeXYWH(x0 - 4, y0 - 4, (dw + 8) * w_e, dh + 8)
        elif wipe_dir == "rl":
            wrect = skia.Rect.MakeXYWH(x0 + dw * (1.0 - w_e) - 4, y0 - 4, (dw + 8) * w_e, dh + 8)
        elif wipe_dir == "bu":
            wrect = skia.Rect.MakeXYWH(x0 - 4, y0 + dh * (1.0 - w_e) - 4, dw + 8, (dh + 8) * w_e)
        elif wipe_dir == "tb":
            wrect = skia.Rect.MakeXYWH(x0 - 4, y0 - 4, dw + 8, (dh + 8) * w_e)
        else:
            wrect = rect
        canvas.clipRect(wrect)
        if alpha > 0.05:
            sp = skia.Paint(Color=skcol((0, 0, 0), 0.42 * alpha), AntiAlias=True)
            canvas.drawRect(skia.Rect.MakeXYWH(x0 + 8, y0 + 14, dw, dh), sp)

    if abs(rot_deg) > 0.01:
        canvas.rotate(rot_deg, cx, cy)
    zw, zh = dw * zoom, dh * zoom
    zrect = skia.Rect.MakeXYWH(cx - zw * 0.5 + pan_x, cy - zh * 0.5 + pan_y, zw, zh)
    canvas.drawImageRect(img, skia.Rect.MakeXYWH(sx0, sy0, sw, sh), zrect, samp,
                         skia.Paint(Alphaf=alpha))
    canvas.restore()

    if highlight is not None and hi_alpha > 0.01 and not circle_mask:
        hx0, hy0, hx1, hy1 = highlight
        hrect = skia.Rect.MakeXYWH(x0 + hx0 * dw, y0 + hy0 * dh, (hx1 - hx0) * dw, (hy1 - hy0) * dh)
        outer = skia.Path()
        outer.addRect(rect)
        outer.addRect(hrect)
        outer.setFillType(skia.PathFillType.kEvenOdd)
        canvas.drawPath(outer, skia.Paint(Color=skcol((12, 12, 12), 0.45 * hi_alpha * alpha)))
        draw_rule(canvas, hrect.left() - 8, hrect.top(), hrect.left() - 8, hrect.bottom(),
                  ACCENT, width=3.5, alpha=hi_alpha * alpha)

    if not circle_mask and wipe >= 0.99:
        bp = skia.Paint(Color=skcol(border_col, 0.30 * alpha),
                        Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True)
        canvas.drawRect(rect, bp)
    elif circle_mask and wipe > 0.05:
        rad = min(dw, dh) * 0.5 * ease(wipe)
        canvas.drawCircle(cx, cy, rad, skia.Paint(Color=skcol(border_col, 0.35 * alpha),
                                                 Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True))
    return (x0, y0, dw, dh)


def draw_sig(canvas: skia.Canvas, sig: skia.Image, x: float, y: float,
             max_w: float, max_h: float, progress: float, alpha: float = 1.0) -> None:
    p = clamp01(progress)
    if p <= 0.005 or alpha <= 0.005:
        return
    sc = min(max_w / sig.width(), max_h / sig.height())
    dw, dh = sig.width() * sc, sig.height() * sc
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    canvas.save()
    canvas.clipRect(skia.Rect.MakeXYWH(x, y, dw * p, dh))
    canvas.drawImageRect(sig, skia.Rect.MakeWH(sig.width(), sig.height()),
                         skia.Rect.MakeXYWH(x, y, dw, dh), samp, skia.Paint(Alphaf=alpha))
    canvas.restore()


# Posições alternadas no topo por cena: (x, align, bar_align)
TITLE_ANCHORS = {
    2:  (96.0, "left"),
    3:  (960.0, "center"),
    4:  (460.0, "left"),
    5:  (1824.0, "right"),
    6:  (960.0, "center"),
    7:  (96.0, "left"),
    8:  (1824.0, "right"),
    9:  (520.0, "left"),
    10: (1824.0, "right"),
    11: (96.0, "left"),
    12: (960.0, "center"),
    13: (1824.0, "right"),
    14: (480.0, "left"),
    15: (960.0, "center"),
    16: (96.0, "left"),
    17: (1824.0, "right"),
    18: (500.0, "left"),
    19: (960.0, "center"),
    20: (96.0, "left"),
}


class SceneRendererV8:
    def __init__(self, assets: AssetBank, tb: TypeBank,
                 shaders: dict[str, skia.RuntimeEffect], gas_sim: dict) -> None:
        self.assets = assets
        self.tb = tb
        self.shaders = shaders
        self.gas = gas_sim

    def draw_bg(self, canvas: skia.Canvas, bg_kind: str, t: float, cool: float = 0.2) -> None:
        if bg_kind == "cosmos":
            draw_shader_rect(canvas, self.shaders["cosmos"], W, H, [W, H, t, cool])
        elif bg_kind == "charcoal":
            b = CHARCOAL_BG
            draw_shader_rect(canvas, self.shaders["dark_plate"], W, H,
                             [W, H, t, b[0]/255.0, b[1]/255.0, b[2]/255.0, 0.25, 0.015])
        elif bg_kind == "heat":
            draw_shader_rect(canvas, self.shaders["heat"], W, H, [W, H, t, 0.72])
        else:
            b = SLATE_BG
            draw_shader_rect(canvas, self.shaders["dark_plate"], W, H,
                             [W, H, t, b[0]/255.0, b[1]/255.0, b[2]/255.0, 0.26, 0.014])

    def draw_top_title(self, canvas: skia.Canvas, num: int, title: str,
                       local: float, dur: float) -> None:
        if not title:
            return
        tx, align = TITLE_ANCHORS.get(num, (96.0, "left"))
        a = min(ease(local / 0.55), ease((dur - local) / 0.45))
        if a <= 0.005:
            return
        slide = (1.0 - ease(local / 0.65)) * (-24.0 if align == "left" else (24.0 if align == "right" else 0.0))
        rw = 56.0 * ease(local / 0.5)
        if align == "left":
            draw_rule(canvas, tx, 56, tx + rw, 56, ACCENT, width=3.5, alpha=a)
        elif align == "right":
            draw_rule(canvas, tx - rw, 56, tx, 56, ACCENT, width=3.5, alpha=a)
        else:
            draw_rule(canvas, tx - rw * 0.5, 56, tx + rw * 0.5, 56, ACCENT, width=3.5, alpha=a)
        self.tb.draw_line(canvas, title, tx + slide, 108, "display", 40, IVORY, alpha=a, align=align)

    def draw_beat(self, canvas: skia.Canvas, sc: dict, beat_idx: int,
                  local: float, dur: float, x: float, y: float, max_w: float,
                  size: float = 31.0, align: str = "left", scrim: bool = False) -> None:
        t0, t1, txt = sc["beats"][beat_idx]
        a = seg_alpha(local, t0, t1, dur, fi=0.45, fo=0.40)
        if a <= 0.005:
            return
        dy = (1.0 - ease((local - t0) / 0.55)) * 18.0
        has_dia = txt.lstrip().startswith("◇")
        if has_dia:
            clean = txt.lstrip("◇ ")
            if align == "left":
                draw_diamond(canvas, x + 8, y + dy - 8, 7.0, ACCENT, alpha=a)
                self.tb.draw_block(canvas, clean, x + 28, y + dy, "sans_italic",
                                   size * 0.94, BODY_INK, max_w - 28, alpha=a, align=align, scrim=scrim)
            else:
                self.tb.draw_block(canvas, "◇ " + clean, x, y + dy, "sans_italic",
                                   size * 0.94, BODY_INK, max_w, alpha=a, align=align, scrim=scrim)
        else:
            self.tb.draw_block(canvas, txt, x, y + dy, "sans", size, BODY_INK,
                               max_w, alpha=a, align=align, scrim=scrim)

    def draw_footer(self, canvas: skia.Canvas, text: str, local: float, dur: float) -> None:
        if not text:
            return
        a = min(ease((local - 0.3) / 0.5), ease((dur - local) / 0.4))
        self.tb.draw_line(canvas, text, 96, 1044, "sans", 13.5, MUTED, alpha=0.58 * a)

    def render_scene(self, canvas: skia.Canvas, sc: dict, t: float) -> None:
        local = t - sc["start"]
        dur = sc["dur"]
        fn = getattr(self, f"sc_{sc['id']}")
        fn(canvas, sc, t, local, dur)
        self.draw_footer(canvas, sc.get("footer", ""), local, dur)

    # ── SC01: Intro demoscene só título ──
    def sc_SC01_intro(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.14)
        cx, cy = W * 0.5, H * 0.5 - 10.0
        a_f = min(ease(local / 0.8), ease((dur - local) / 0.65))
        conv = 1.0 + (1.0 - ease(local / 3.2)) * 0.28
        for idx, (rad, spd, col, deg) in enumerate((
            (380, 0.14, GOLD, 240), (285, -0.22, ACCENT, 195), (195, 0.34, COLD, 220),
        )):
            r = rad * conv
            ang = local * spd + idx * 1.15
            p = skia.Paint(Color=skcol(col, 0.30 * a_f), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=1.8, AntiAlias=True)
            canvas.drawArc(skia.Rect.MakeXYWH(cx - r, cy - r, r * 2, r * 2),
                           math.degrees(ang), deg, False, p)
            canvas.drawCircle(cx + r * math.cos(ang), cy + r * math.sin(ang), 4.5,
                              skia.Paint(Color=skcol(col, 0.78 * a_f), AntiAlias=True))

        rw = 110.0 * ease((local - 0.35) / 0.8)
        draw_rule(canvas, cx - rw * 0.5, cy - 68, cx + rw * 0.5, cy - 68, ACCENT, width=3.5, alpha=a_f)
        words = [("Conquistar", 0.5), ("o", 1.3), ("tempo", 1.9)]
        gap = 20.0
        tot_w = sum(self.tb.measure(w, "display", 76.0) for w, _ in words) + gap * 2
        wx = cx - tot_w * 0.5
        for w, t0 in words:
            wa = min(ease((local - t0) / 0.6), ease((dur - local) / 0.6))
            wy = cy + 16 + (1.0 - ease((local - t0) / 0.65)) * 18.0
            self.tb.draw_line(canvas, w, wx, wy, "display", 76.0, IVORY, alpha=wa)
            wx += self.tb.measure(w, "display", 76.0) + gap

    # ── SC02: Disco cósmico grande em palco + texto desloca de baixo-esq para meio-esq ──
    def sc_SC02_inicio(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        u = clamp01(local / dur)
        self.draw_bg(canvas, "cosmos", t, cool=0.10 + 0.78 * u)
        self.draw_top_title(canvas, 2, sc["title"], local, dur)

        cx, cy, rad = 1280.0, 505.0, 390.0
        p1 = clamp01(1.0 - max(0.0, local - 3.2) / 1.1)
        p2 = clamp01((local - 3.0) / 1.1) * clamp01(1.0 - max(0.0, local - 6.8) / 1.1)
        p3 = clamp01((local - 6.6) / 1.1)
        canvas.save()
        clip = skia.Path()
        clip.addCircle(cx, cy, rad)
        canvas.clipPath(clip, doAntiAlias=True)
        samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        for fn, a in (("cmb.jpg", p1), ("carina_nebula.jpg", p2), ("earth.jpg", p3)):
            if a <= 0.01:
                continue
            im = self.assets.get(fn, "natural")
            z = 1.0 + 0.08 * u
            sc_i = max((rad * 2 * z) / im.width(), (rad * 2 * z) / im.height())
            dw, dh = im.width() * sc_i, im.height() * sc_i
            canvas.drawImageRect(im, skia.Rect.MakeWH(im.width(), im.height()),
                                 skia.Rect.MakeXYWH(cx - dw * 0.5, cy - dh * 0.5, dw, dh),
                                 samp, skia.Paint(Alphaf=a))
        canvas.restore()
        canvas.drawCircle(cx, cy, rad, skia.Paint(Color=skcol(GOLD, 0.35),
                                                 Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True))

        age = 13.8 * ((1.0 - ease(u)) ** 2.2)
        lbl = f"{age:.1f} Ga" if age >= 0.15 else "presente"
        self.tb.draw_line(canvas, f"ESCALA CÓSMICA · {lbl.upper()}", cx, cy + rad + 52,
                          "sans", 16, GOLD, align="center", tracking=2.2)

        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=680, max_w=640, size=34)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=380, max_w=640, size=34)

    # ── SC03: Reverso (imagem à ESQUERDA, texto à DIREITA) — 1 foco de cada vez ──
    def sc_SC03_vida(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.52)
        self.draw_top_title(canvas, 3, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 5.8, dur, fi=0.6, fo=0.6)
        a2 = seg_alpha(local, 5.4, dur, dur, fi=0.7, fo=0.5)
        draw_hero(canvas, self.assets.get("haeckel_stephoidea.jpg", "natural"),
                  560, 555, 720, 740, alpha=a1, zoom=1.0 + 0.07 * ease(local / 5.5),
                  wipe=ease(local / 0.8), circle_mask=True)
        draw_hero(canvas, self.assets.get("haeckel_tree_1874.jpg", "warm_plate"),
                  560, 555, 720, 780, alpha=a2, wipe=ease((local - 5.4) / 3.4), wipe_dir="bu")

        self.draw_beat(canvas, sc, 0, local, dur, x=1060, y=350, max_w=720, size=35)
        self.draw_beat(canvas, sc, 1, local, dur, x=1060, y=620, max_w=720, size=38)

    # ── SC04: Figuier (direita, calor) → corte cinemático para Biface (esquerda, texto direita) ──
    def sc_SC04_natureza(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "heat", t)
        self.draw_top_title(canvas, 4, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 5.6, dur, fi=0.6, fo=0.55)
        a2 = seg_alpha(local, 5.2, dur, dur, fi=0.65, fo=0.5)
        draw_hero(canvas, self.assets.get("figuier_1870.png", "warm_plate"),
                  1320, 555, 760, 780, alpha=a1, zoom=1.0 + 0.06 * ease(local / 5.5),
                  wipe=ease(local / 0.9), wipe_dir="tb")
        draw_hero(canvas, self.assets.get("biface_acheulean.jpg", "natural"),
                  600, 560, 820, 680, alpha=a2, zoom=1.0 + 0.07 * ease((local - 5.2) / 6.0),
                  wipe=ease((local - 5.2) / 0.8), circle_mask=True)

        self.draw_beat(canvas, sc, 0, local, dur, x=120, y=420, max_w=680, size=34)
        self.draw_beat(canvas, sc, 1, local, dur, x=1120, y=450, max_w=680, size=31)

    # ── SC05: Sequência horizontal 1 a 1 (Lascaux → Plimpton → Euclides → Anticítera) ──
    def sc_SC05_escrita(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_top_title(canvas, 5, sc["title"], local, dur)

        seq = [
            ("lascaux_painting.jpg", "natural", 0.0, 3.2, 600, 520, "lr"),
            ("plimpton_322.jpg", "natural", 2.9, 6.2, 600, 540, "rl"),
            ("euclid_p_oxy_29.jpg", "warm_plate", 5.8, 9.2, 1280, 540, "bu"),
            ("antikythera_1.jpg", "natural", 8.8, dur, 1280, 540, "lr"),
        ]
        for fn, md, t0, t1, cx, cy, wd in seq:
            a = seg_alpha(local, t0, t1, dur, fi=0.5, fo=0.45)
            draw_hero(canvas, self.assets.get(fn, md), cx, cy, 860, 620, alpha=a,
                      zoom=1.0 + 0.05 * ease((local - t0) / 3.0),
                      wipe=ease((local - t0) / 0.7), wipe_dir=wd)
        if 6.2 <= local <= 9.0:
            ga = seg_alpha(local, 6.2, 9.0, dur, fi=0.4, fo=0.4) * 0.72
            canvas.drawCircle(1280, 540, 155, skia.Paint(Color=skcol(ACCENT, ga),
                                                         Style=skia.Paint.kStroke_Style, StrokeWidth=2.4, AntiAlias=True))

        self.draw_beat(canvas, sc, 0, local, dur, x=1120, y=340, max_w=660, size=34)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=640, max_w=660, size=34)

    # ── SC06: 5 Marcos em sequência solene centrada (1 de cada vez + faixa inferior/topo alternados) ──
    def sc_SC06_arquitectura(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_top_title(canvas, 6, sc["title"], local, dur)

        seq = [
            ("stonehenge.jpg", "natural", 0.0, 2.9, 0.0, "lr"),
            ("pont_du_gard.jpg", "natural", 2.6, 5.5, 0.0, "rl"),
            ("villard_perpetuum.jpg", "warm_plate", 5.2, 8.2, 1.0, "bu"),
            ("batalha_monastery.jpg", "natural", 7.8, 10.8, 0.0, "lr"),
            ("prague_clock.jpg", "natural", 10.4, dur, 0.0, "tb"),
        ]
        for fn, md, t0, t1, spin, wd in seq:
            a = seg_alpha(local, t0, t1, dur, fi=0.45, fo=0.42)
            rot = spin * (local - t0) * 5.0 if spin else 0.0
            draw_hero(canvas, self.assets.get(fn, md), 1180, 545, 980, 660, alpha=a,
                      zoom=1.0 + 0.05 * ease((local - t0) / 3.0), rot_deg=rot,
                      wipe=ease((local - t0) / 0.65), wipe_dir=wd)

        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=300, max_w=540, size=31)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=620, max_w=540, size=31)

    # ── SC07: Newton — Blaeu panorâmico (texto baixo-esq) → zoom Cellarius + Principia (texto dir.) ──
    def sc_SC07_newton(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_top_title(canvas, 7, sc["title"], local, dur)

        a_ship = seg_alpha(local, 0.0, 3.3, dur)
        a_blaeu = seg_alpha(local, 2.9, 6.4, dur)
        a_sky = seg_alpha(local, 5.9, 9.8, dur)
        a_princ = seg_alpha(local, 9.2, dur, dur)

        draw_hero(canvas, self.assets.get("ship.jpg", "natural"), 1180, 500, 920, 620, alpha=a_ship, zoom=1.05, wipe=ease(local/0.7))
        draw_hero(canvas, self.assets.get("blaeu_world_1664.jpg", "natural"), 960, 520, 1220, 680,
                  alpha=a_blaeu, zoom=1.08, pan_x=(local - 2.9) * -18.0, wipe=ease((local - 2.9)/0.7), wipe_dir="lr")
        draw_hero(canvas, self.assets.get("cellarius_macrocosmica.jpg", "natural"), 620, 540, 820, 660,
                  alpha=a_sky, circle_mask=True, wipe=ease((local - 5.9)/0.85))
        if a_sky > 0.05:
            ang = local * 1.5
            canvas.drawOval(skia.Rect.MakeXYWH(620 - 210, 540 - 125, 420, 250),
                            skia.Paint(Color=skcol(GOLD, 0.5 * a_sky), Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True))
            canvas.drawCircle(620 + 210 * math.cos(ang), 540 + 125 * math.sin(ang), 7.5,
                              skia.Paint(Color=skcol(ACCENT, a_sky), AntiAlias=True))
        draw_hero(canvas, self.assets.get("newton_principia.jpg", "warm_plate"), 580, 545, 580, 740,
                  alpha=a_princ, zoom=1.0 + 0.05 * ease((local - 9.2)/4.0), wipe=ease((local - 9.2)/0.7), wipe_dir="bu")

        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=680, max_w=720, size=31, scrim=True)
        self.draw_beat(canvas, sc, 1, local, dur, x=1120, y=420, max_w=680, size=33)

    # ── SC08: Lente óptica circular: Herschel 1789 → Hooke Micrographia → Merian ──
    def sc_SC08_instrumentos(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_top_title(canvas, 8, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 5.6, dur)
        a2 = seg_alpha(local, 5.2, 8.8, dur)
        a3 = seg_alpha(local, 8.4, dur, dur)

        draw_hero(canvas, self.assets.get("herschel_telescope_1789.jpg", "natural"),
                  620, 540, 780, 740, alpha=a1, circle_mask=True, wipe=ease(local/0.85), zoom=1.0 + 0.05*(local/5.5))
        draw_hero(canvas, self.assets.get("hooke_micrographia.jpg", "warm_plate"),
                  1260, 530, 880, 680, alpha=a2, circle_mask=True, wipe=ease((local - 5.2)/0.85))
        draw_hero(canvas, self.assets.get("merian_1705.jpg", "natural"),
                  1320, 555, 620, 780, alpha=a3, wipe=ease((local - 8.4)/0.8), wipe_dir="tb", zoom=1.04)

        self.draw_beat(canvas, sc, 0, local, dur, x=1120, y=380, max_w=680, size=33)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=560, max_w=660, size=33)

    # ── SC09: O tempo — Harrison (pêndulo 1 Hz esquerda) → Estocolmo → Torre de Rouen ──
    def sc_SC09_tempo(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_top_title(canvas, 9, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 5.6, dur)
        a2 = seg_alpha(local, 5.2, 8.6, dur)
        a3 = seg_alpha(local, 8.2, dur, dur)

        draw_hero(canvas, self.assets.get("harrison_chronometer.jpg", "natural"),
                  600, 540, 640, 740, alpha=a1, circle_mask=True, wipe=ease(local/0.8))
        draw_hero(canvas, self.assets.get("stockholm_bracket_clock_1760s.jpg", "natural"),
                  1320, 545, 560, 760, alpha=a2, wipe=ease((local - 5.2)/0.7), wipe_dir="bu")
        draw_hero(canvas, self.assets.get("gros_horloge_rouen.jpg", "natural"),
                  1320, 545, 620, 780, alpha=a3, zoom=1.0 + 0.06 * ease((local - 8.2)/4.0), wipe=ease((local - 8.2)/0.75), wipe_dir="tb")

        # Relógio vectorial a 1 Hz que acompanha toda a cena num canto livre
        theta = 0.28 * math.sin(local * math.pi * 2.0)
        ox, oy = 960.0, 260.0
        ca = min(ease(local/0.5), ease((dur - local)/0.5))
        canvas.drawCircle(ox, oy, 54, skia.Paint(Color=skcol(GOLD, 0.28 * ca), Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))
        bx, by = ox + 46 * math.sin(theta), oy + 46 * math.cos(theta)
        draw_rule(canvas, ox, oy - 22, bx, by, GOLD, width=2.2, alpha=0.8 * ca)
        canvas.drawCircle(bx, by, 5.5, skia.Paint(Color=skcol(ACCENT, 0.9 * ca), AntiAlias=True))

        self.draw_beat(canvas, sc, 0, local, dur, x=1120, y=420, max_w=660, size=34)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=480, max_w=680, size=34)

    # ── SC10: Spinning Jenny → Tull 1762 → Diderot → Soho Manufactory panorâmico ──
    def sc_SC10_trabalho(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_top_title(canvas, 10, sc["title"], local, dur)

        seq = [
            ("spinning_jenny.jpg", "natural", 0.0, 3.3, 620, 540, 820, 620, "lr"),
            ("jethro_tull_seed_drill_1762.png", "warm_plate", 3.0, 6.2, 620, 545, 580, 740, "bu"),
            ("diderot_watermill.jpg", "natural", 5.8, 9.2, 1300, 545, 620, 760, "tb"),
            ("soho_manufactory.jpg", "natural", 8.8, dur, 960, 485, 1140, 640, "lr"),
        ]
        for fn, md, t0, t1, cx, cy, mw, mh, wd in seq:
            a = seg_alpha(local, t0, t1, dur)
            draw_hero(canvas, self.assets.get(fn, md), cx, cy, mw, mh, alpha=a,
                      zoom=1.0 + 0.04 * ease((local - t0)/3.0), wipe=ease((local - t0)/0.65), wipe_dir=wd)

        self.draw_beat(canvas, sc, 0, local, dur, x=1120, y=380, max_w=660, size=32)
        if local < 8.8:
            self.draw_beat(canvas, sc, 1, local, dur, x=110, y=400, max_w=660, size=31)
        else:
            self.draw_beat(canvas, sc, 1, local, dur, x=960, y=820, max_w=1340, size=29, align="center", scrim=True)

    # ── SC11: Autómatos → Anatomia → Pausa solene centrada + Paley (<= 19 s) ──
    def sc_SC11_homem_maquina(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_top_title(canvas, 11, sc["title"], local, dur)

        a1a = seg_alpha(local, 0.0, 3.4, dur)
        a1b = seg_alpha(local, 2.8, 6.4, dur)
        a2a = seg_alpha(local, 5.9, 9.4, dur)
        a2b = seg_alpha(local, 8.9, 12.6, dur)
        a3 = seg_alpha(local, 12.2, dur, dur)

        draw_hero(canvas, self.assets.get("jaquetdroz_writer.jpg", "natural"),
                  1320, 540, 620, 740, alpha=a1a, wipe=ease(local/0.7), wipe_dir="lr")
        draw_hero(canvas, self.assets.get("jaquetdroz_writer_interior.jpg", "natural"),
                  1320, 540, 580, 760, alpha=a1b, zoom=1.06, wipe=ease((local - 2.8)/0.7), wipe_dir="rl")
        draw_hero(canvas, self.assets.get("albinus_anatomy.jpg", "natural"),
                  580, 545, 580, 760, alpha=a2a, wipe=ease((local - 5.9)/0.75), wipe_dir="bu")
        draw_hero(canvas, self.assets.get("lamettrie.jpg", "warm_plate"),
                  580, 545, 580, 740, alpha=a2b, wipe=ease((local - 8.9)/0.7), wipe_dir="lr")
        draw_hero(canvas, self.assets.get("paley.jpg", "natural"),
                  1360, 545, 560, 720, alpha=a3, zoom=1.05, wipe=ease((local - 12.2)/0.8))

        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=380, max_w=640, size=32)
        self.draw_beat(canvas, sc, 1, local, dur, x=1120, y=420, max_w=680, size=31)
        self.draw_beat(canvas, sc, 2, local, dur, x=110, y=420, max_w=720, size=31)

    # ── SC12: Papin → Newcomen → Watt panorâmico (1 foco por instante) ──
    def sc_SC12_vapor(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "heat", t)
        self.draw_top_title(canvas, 12, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 3.3, dur)
        a2 = seg_alpha(local, 2.9, 6.2, dur)
        a3 = seg_alpha(local, 5.8, dur, dur)

        draw_hero(canvas, self.assets.get("denis_papin_1689.jpg", "natural"),
                  580, 545, 560, 740, alpha=a1, wipe=ease(local/0.7), wipe_dir="bu")
        draw_hero(canvas, self.assets.get("newcomen_beighton_1717.jpg", "warm_plate"),
                  580, 545, 580, 760, alpha=a2, wipe=ease((local - 2.9)/0.7), wipe_dir="tb")
        draw_hero(canvas, self.assets.get("watt_painting.jpg", "natural"),
                  1260, 530, 980, 680, alpha=a3, zoom=1.0 + 0.05*ease((local - 5.8)/6.5), wipe=ease((local - 5.8)/0.8))
        draw_sig(canvas, self.assets.get("sig_watt.png", "sig_light"), 120, 690, 280, 95,
                 progress=(local - 6.5) / 2.2, alpha=a3)

        self.draw_beat(canvas, sc, 0, local, dur, x=1120, y=420, max_w=660, size=34)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=340, max_w=640, size=32)

    # ── SC13: Lazare Carnot (esferas + breve textura p. 255 -> frase final sozinha centrada!) ──
    def sc_SC13_lazare(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_top_title(canvas, 13, sc["title"], local, dur)

        a1a = seg_alpha(local, 0.0, 2.8, dur)
        a1b = seg_alpha(local, 2.5, 5.2, dur)
        a_p255 = seg_alpha(local, 5.2, 7.4, dur, fi=0.45, fo=0.45)  # SÓ ~2.2 s!
        a_col = seg_alpha(local, 5.0, 10.6, dur)

        draw_hero(canvas, self.assets.get("lazare_carnot.jpg", "natural"), 1300, 540, 580, 740, alpha=a1a, wipe=ease(local/0.7))
        draw_hero(canvas, self.assets.get("lcarnot_1803_title.png", "warm_plate"), 1300, 540, 560, 760, alpha=a1b, wipe=ease((local - 2.5)/0.6))
        draw_sig(canvas, self.assets.get("sig_lazare.png", "sig_light"), 120, 690, 280, 95, progress=local/2.0, alpha=min(a1a + a1b, 1.0))

        draw_hero(canvas, self.assets.get("lcarnot_1803_p255_choc.png", "warm_plate"),
                  620, 460, 780, 320, alpha=a_p255, highlight=(0.05, 0.35, 0.95, 0.65), hi_alpha=a_p255)

        if a_col > 0.01:
            cy = 710.0
            u = clamp01((local - 5.0) / 5.4)
            damp = math.exp(-u * 2.8)
            x1 = 620.0 - abs(math.cos(u * math.pi * 3.5)) * 280.0 * damp
            x2 = 620.0 + abs(math.cos(u * math.pi * 3.5)) * 280.0 * damp
            draw_rule(canvas, 280, cy, 960, cy, MUTED, width=1.6, alpha=0.45 * a_col)
            canvas.drawCircle(x1, cy, 20, skia.Paint(Color=skcol(GOLD, 0.92 * a_col), AntiAlias=True))
            canvas.drawCircle(x2, cy, 20, skia.Paint(Color=skcol(ACCENT, 0.92 * a_col), AntiAlias=True))

        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=380, max_w=720, size=31)
        self.draw_beat(canvas, sc, 1, local, dur, x=1120, y=460, max_w=680, size=32)
        self.draw_beat(canvas, sc, 2, local, dur, x=960, y=450, max_w=1100, size=36, align="center")

    # ── SC14: Sadi Carnot — 3 compassos distintos sem menção ao calórico ──
    def sc_SC14_sadi(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_top_title(canvas, 14, sc["title"], local, dur)

        a1a = seg_alpha(local, 0.0, 3.2, dur)
        a1b = seg_alpha(local, 2.9, 6.2, dur)
        a2 = seg_alpha(local, 5.9, 11.8, dur)
        a3 = seg_alpha(local, 11.5, dur, dur)

        draw_hero(canvas, self.assets.get("sadi_carnot.jpg", "natural"), 580, 545, 560, 720, alpha=a1a, wipe=ease(local/0.7))
        draw_hero(canvas, self.assets.get("carnot_1824_title.png", "warm_plate"), 580, 545, 560, 740, alpha=a1b, wipe=ease((local - 2.9)/0.6))
        draw_sig(canvas, self.assets.get("sig_sadi.png", "sig_light"), 1080, 740, 260, 85, progress=local/2.4, alpha=min(a1a + a1b, 1.0))

        draw_hero(canvas, self.assets.get("carnot_1824_p38_quote.png", "warm_plate"),
                  1260, 545, 860, 480, alpha=a2, highlight=(0.04, 0.25, 0.96, 0.78), hi_alpha=a2)

        if a3 > 0.01:
            draw_hero(canvas, self.assets.get("clapeyron_1837_fig1.png", "warm_plate"),
                      1160, 535, 560, 580, alpha=a3, wipe=ease((local - 11.5)/0.7))
            bx, by = 1660.0, 535.0
            canvas.drawRect(skia.Rect.MakeXYWH(bx - 125, by - 220, 250, 74), skia.Paint(Color=skcol(ACCENT, 0.85 * a3)))
            self.tb.draw_line(canvas, "QUENTE (T_H)", bx, by - 176, "sans", 19, IVORY, alpha=a3, align="center")
            draw_rule(canvas, bx, by - 134, bx, by + 134, GOLD, width=4.0, alpha=a3)
            canvas.drawCircle(bx, by, 40, skia.Paint(Color=skcol(GOLD, 0.92 * a3), AntiAlias=True))
            self.tb.draw_line(canvas, "W", bx, by + 10, "display", 26, CHARCOAL_BG, alpha=a3, align="center")
            canvas.drawRect(skia.Rect.MakeXYWH(bx - 125, by + 146, 250, 74), skia.Paint(Color=skcol(COLD, 0.85 * a3)))
            self.tb.draw_line(canvas, "FRIO (T_C)", bx, by + 190, "sans", 19, IVORY, alpha=a3, align="center")

        self.draw_beat(canvas, sc, 0, local, dur, x=1080, y=340, max_w=720, size=29)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=420, max_w=640, size=33)
        self.draw_beat(canvas, sc, 2, local, dur, x=110, y=400, max_w=680, size=31)

    # ── SC15: Leis — Joule → Clausius + Seta → Thomson + Kelvin (morte térmica) ──
    def sc_SC15_leis(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_top_title(canvas, 15, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 5.5, dur)
        a2 = seg_alpha(local, 5.6, 11.2, dur)
        a3a = seg_alpha(local, 11.3, 14.5, dur)
        a3b = seg_alpha(local, 14.4, dur, dur)

        draw_hero(canvas, self.assets.get("joule_apparatus.png", "warm_plate"), 580, 540, 680, 680, alpha=a1, wipe=ease(local/0.7))
        draw_hero(canvas, self.assets.get("clausius_quote.png", "warm_plate"), 1280, 520, 800, 620, alpha=a2, wipe=ease((local - 5.2)/0.75))
        if a2 > 0.05:
            ar_x = 920.0 + 700.0 * ease((local - 5.4) / 3.0)
            draw_rule(canvas, 920, 880, ar_x, 880, ACCENT, width=3.5, alpha=a2)
        draw_hero(canvas, self.assets.get("thomson_1852_p304.png", "warm_plate"), 1260, 440, 740, 480, alpha=a3a, wipe=ease((local - 10.9)/0.6))
        draw_hero(canvas, self.assets.get("kelvin2.jpg", "natural"), 1320, 440, 560, 560, alpha=a3b, circle_mask=True, wipe=ease((local - 14.0)/0.6))

        self.draw_beat(canvas, sc, 0, local, dur, x=1120, y=420, max_w=680, size=32)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=400, max_w=660, size=31)
        self.draw_beat(canvas, sc, 2, local, dur, x=960, y=735, max_w=1380, size=27, align="center", scrim=True)

    # ── SC16: Boltzmann — Fase 1 simulação centrada / Fase 2 portrait + Gastheorie + S = k log W ──
    def sc_SC16_boltzmann(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_top_title(canvas, 16, sc["title"], local, dur)

        a_sim = seg_alpha(local, 0.0, 7.8, dur, fi=0.6, fo=0.55)
        a_doc = seg_alpha(local, 7.5, dur, dur, fi=0.65, fo=0.5)

        if a_sim > 0.01:
            fps = self.gas["fps"]
            f_idx = min(len(self.gas["pos"]) - 1, max(0, int(local * fps)))
            pos, spd = self.gas["pos"][f_idx], self.gas["spd"][f_idx]
            bx, by, bw, bh = 160.0, 260.0, 720.0, 560.0
            canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh), skia.Paint(Color=skcol((10, 13, 19), a_sim)))
            canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh),
                            skia.Paint(Color=skcol(IVORY, 0.35 * a_sim), Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))

            wopen = self.gas["wall_open_t"]
            if local < wopen + 0.6:
                op = ease((local - wopen) / 0.6)
                draw_rule(canvas, bx + bw * 0.5, by, bx + bw * 0.5, by + bh * 0.5 * (1.0 - op), GOLD, 2.5, (1.0 - op) * a_sim)
                draw_rule(canvas, bx + bw * 0.5, by + bh * (0.5 + 0.5 * op), bx + bw * 0.5, by + bh, GOLD, 2.5, (1.0 - op) * a_sim)

            for i in range(len(pos)):
                px, py = bx + float(pos[i, 0]) * bw, by + float(pos[i, 1]) * bh
                vn = clamp01((float(spd[i]) - 0.10) / 0.72)
                col = (int(COLD[0] + (ACCENT[0] - COLD[0]) * vn), int(COLD[1] + (ACCENT[1] - COLD[1]) * vn), int(COLD[2] + (ACCENT[2] - COLD[2]) * vn))
                canvas.drawCircle(px, py, 6.8, skia.Paint(Color=skcol(col, 0.25 * a_sim), AntiAlias=True))
                canvas.drawCircle(px, py, 4.0, skia.Paint(Color=skcol(col, 0.96 * a_sim), AntiAlias=True))

            gx, gy, gw, gh = 1040.0, 480.0, 740.0, 320.0
            self.tb.draw_line(canvas, "S(t) = k log W(t)", gx, 435, "display", 32, IVORY, alpha=a_sim)
            draw_rule(canvas, gx, gy, gx, gy + gh, MUTED, 1.5, 0.5 * a_sim)
            draw_rule(canvas, gx, gy + gh, gx + gw, gy + gh, MUTED, 1.5, 0.5 * a_sim)
            lw = self.gas["logw"]
            s_min, s_max = float(np.min(lw)) - 2.0, float(np.max(lw)) + 4.0
            ep = skia.Path()
            for k in range(f_idx + 1):
                ex = gx + (k / max(1, len(lw) - 1)) * gw
                ey = gy + gh - ((float(lw[k]) - s_min) / max(1.0, s_max - s_min)) * gh * 0.90
                ep.moveTo(ex, ey) if k == 0 else ep.lineTo(ex, ey)
            canvas.drawPath(ep, skia.Paint(Color=skcol(ACCENT, 0.95 * a_sim), Style=skia.Paint.kStroke_Style, StrokeWidth=3.0, AntiAlias=True))

        if a_doc > 0.01:
            draw_hero(canvas, self.assets.get("boltzmann4.jpg", "natural"), 420, 540, 520, 680, alpha=a_doc, wipe=ease((local - 7.5)/0.7))
            draw_hero(canvas, self.assets.get("boltzmann_1896_p115_wahrscheinlichkeit.png", "warm_plate"),
                      1280, 740, 860, 260, alpha=a_doc, highlight=(0.0, 0.44, 1.0, 0.92), hi_alpha=a_doc)
            self.tb.draw_line(canvas, "S = k log W", 860, 495, "display", 72, IVORY, alpha=a_doc)
            self.tb.draw_line(canvas, "NOTAÇÃO CONSAGRADA POR PLANCK", 864, 538, "sans", 15, GOLD, alpha=a_doc, tracking=2.0)

        self.draw_beat(canvas, sc, 0, local, dur, x=1040, y=220, max_w=760, size=31)
        self.draw_beat(canvas, sc, 1, local, dur, x=860, y=220, max_w=880, size=31)

    # ── SC17: Séc XX — Corte electro rápido 1 a 1 (Solvay → ENIAC → Transístor) ──
    def sc_SC17_sec20(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_top_title(canvas, 17, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 4.2, dur)
        a2 = seg_alpha(local, 3.9, 8.2, dur)
        a3 = seg_alpha(local, 7.8, dur, dur)

        draw_hero(canvas, self.assets.get("solvay_1927.jpg", "natural"), 580, 540, 840, 640, alpha=a1, wipe=ease(local/0.6), wipe_dir="lr")
        draw_hero(canvas, self.assets.get("eniac.jpg", "natural"), 580, 540, 860, 640, alpha=a2, wipe=ease((local - 3.9)/0.6), wipe_dir="rl")
        draw_hero(canvas, self.assets.get("transistor_1947.jpg", "natural"), 580, 545, 740, 720, alpha=a3, zoom=1.06, circle_mask=True, wipe=ease((local - 7.8)/0.7))

        self.draw_beat(canvas, sc, 0, local, dur, x=1120, y=380, max_w=660, size=31)
        self.draw_beat(canvas, sc, 1, local, dur, x=1120, y=420, max_w=680, size=31)

    # ── SC18: Informação — Shannon/Turing → Telstar/ARPANET → Landauer limit ──
    def sc_SC18_informacao(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.80)
        self.draw_top_title(canvas, 18, sc["title"], local, dur)

        a1 = seg_alpha(local, 0.0, 5.7, dur)
        a2a = seg_alpha(local, 5.4, 8.3, dur)
        a2b = seg_alpha(local, 7.9, 11.2, dur)
        a3 = seg_alpha(local, 10.9, dur, dur)

        draw_hero(canvas, self.assets.get("shannon_portrait.jpg", "natural"), 1140, 530, 340, 500, alpha=a1, wipe=ease(local/0.6))
        draw_hero(canvas, self.assets.get("turing_1928.jpg", "natural"), 1540, 530, 340, 500, alpha=a1, wipe=ease((local - 0.5)/0.6))
        draw_hero(canvas, self.assets.get("telstar_1.jpg", "natural"), 580, 540, 660, 660, alpha=a2a, circle_mask=True, wipe=ease((local - 5.4)/0.7))
        draw_hero(canvas, self.assets.get("arpanet_1977.png", "warm_plate"), 580, 540, 860, 620, alpha=a2b, wipe=ease((local - 7.9)/0.65), wipe_dir="lr")
        draw_hero(canvas, self.assets.get("skia_v8_landauer.png", "natural"), 1280, 540, 920, 640, alpha=a3, zoom=1.0 + 0.04*ease((local - 10.9)/5.0), wipe=ease((local - 10.9)/0.7))

        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=280, max_w=720, size=29)
        self.draw_beat(canvas, sc, 1, local, dur, x=1120, y=440, max_w=680, size=34)
        self.draw_beat(canvas, sc, 2, local, dur, x=110, y=420, max_w=640, size=33)

    # ── SC19: Inteligência — Malha de atenção animada → Eco Jaquet-Droz cropado ──
    def sc_SC19_inteligencia(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.85)
        draw_shader_rect(canvas, self.shaders["lattice"], W, H, [W, H, t, 0.45])
        self.draw_top_title(canvas, 19, sc["title"], local, dur)

        a_lat = seg_alpha(local, 0.0, 6.2, dur)
        if a_lat > 0.01:
            cols_x = [980.0, 1180.0, 1380.0, 1580.0]
            rows_y = [300.0, 440.0, 580.0, 720.0]
            for ci in range(3):
                for r1 in rows_y:
                    for r2 in rows_y:
                        pulse = 0.25 + 0.75 * max(0.0, math.sin(local * 2.4 - ci * 0.85 - r1 * 0.01))
                        col = ACCENT if ci == 2 and r2 == rows_y[1] else COLD
                        draw_rule(canvas, cols_x[ci], r1, cols_x[ci + 1], r2, col, width=1.6, alpha=0.38 * pulse * a_lat)
            for ci, x in enumerate(cols_x):
                for y in rows_y:
                    col = ACCENT if (ci == 3 and y == rows_y[1]) else (GOLD if ci == 0 else IVORY)
                    canvas.drawCircle(x, y, 7.0, skia.Paint(Color=skcol(col, 0.92 * a_lat), AntiAlias=True))

        a_jq = seg_alpha(local, 5.7, dur, dur)
        draw_hero(canvas, self.assets.get("jaquetdroz_writer.jpg", "natural"),
                  1360, 540, 620, 740, alpha=a_jq, zoom=1.04,
                  crop=(0.28, 0.0, 0.83, 0.68), wipe=ease((local - 5.7)/0.8), wipe_dir="bu")

        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=420, max_w=680, size=34)
        self.draw_beat(canvas, sc, 1, local, dur, x=110, y=400, max_w=740, size=31)

    # ── SC20: Fecho em aberto — Horizonte silencioso sem texto em cima + perguntas centradas ──
    def sc_SC20_fecho(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.95)
        draw_shader_rect(canvas, self.shaders["lattice"], W, H, [W, H, t, 0.20 * (1.0 - ease(local/dur))])
        self.draw_top_title(canvas, 20, sc["title"], local, dur)

        a_im = seg_alpha(local, 0.0, 5.5, dur)
        draw_hero(canvas, self.assets.get("skia_v8_horizon.png", "natural"),
                  1320, 540, 820, 560, alpha=a_im, border_col=GOLD, wipe=ease(local/1.0))

        # Beat 0 à esquerda junto ao horizonte; Beats 1–3 centrados em pausa solene
        self.draw_beat(canvas, sc, 0, local, dur, x=110, y=340, max_w=660, size=29)
        for bi in (1, 2, 3):
            self.draw_beat(canvas, sc, bi, local, dur, x=960, y=480, max_w=1080, size=38, align="center")

    # ── SC21: Outro — Inverso da Intro ──
    def sc_SC21_outro(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=1.0)
        cx, cy = W * 0.5, H * 0.5
        a_all = min(ease(local / 0.8), ease((dur - local) / 1.4))
        decomp = 1.0 + 0.48 * ease(local / dur)
        for idx, (rad, spd, col, deg) in enumerate((
            (380, -0.10, GOLD, 220), (285, 0.16, ACCENT, 180), (195, -0.24, COLD, 200),
        )):
            r = rad * decomp
            ang = -local * spd + idx * 1.1
            p = skia.Paint(Color=skcol(col, 0.20 * a_all * (1.0 - ease(local / dur))),
                           Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True)
            canvas.drawArc(skia.Rect.MakeXYWH(cx - r, cy - r, r * 2, r * 2), math.degrees(ang), deg, False, p)

        a1 = min(ease((local - 0.3) / 0.8), ease((dur - local - 0.8) / 1.0))
        a2 = min(ease((local - 1.3) / 0.8), ease((dur - local - 0.5) / 1.0))
        self.tb.draw_block(canvas, "aiGenerated demo (antigravity + gemini H, deepseek, Hy4 + Skia)\ntexto e prompting · pmpfe",
                           cx, 250, "display", 26, BODY_INK, 1200, alpha=a1, align="center")
        self.tb.draw_line(canvas, "Inércia 2026", cx, 460, "display", 38, GOLD, alpha=a1, align="center")
        for gi, gln in enumerate(("Greetz cAmArAdAs", "icid", "saruga", "jeenio")):
            self.tb.draw_line(canvas, gln, cx, 560 + gi * 44, "display", 26, MUTED, alpha=a2, align="center")
