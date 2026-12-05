"""Cenas Skia GPU + SkSL — TermoLLM v8.4 («Conquistar o tempo»).

Optimizado para 60 fps em Intel iGPU, com rodapés dinâmicos por momento,
Vitrúvio e Micrographia sem cortes, diagrama Carnot-Clapeyron completo,
ARPANET geográfica, clock de CPU na cena 19 e coração/clock + créditos em scroll na cena 21.
"""

from __future__ import annotations

import math
import re
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageOps
import skia

from script_v8 import OUTRO_REFS
from shaders_v8 import draw_morph_bg

ROOT = Path(__file__).resolve().parents[2]
W, H = 1920, 1080

CHARCOAL_BG = (22, 20, 18)
IVORY = (244, 239, 230)
BODY_INK = (234, 229, 218)
MUTED = (176, 169, 156)
ACCENT = (228, 96, 58)
GOLD = (212, 171, 102)
COLD = (122, 174, 218)


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease(x: float) -> float:
    t = clamp01(x)
    return t * t * (3.0 - 2.0 * t)


def seg_alpha(local: float, t0: float, t1: float, dur: float,
              fi: float = 0.55, fo: float = 0.50) -> float:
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


class TypeBank:
    """Família tipográfica unificada em Space Grotesk (+ cache de métricas para 60 fps estáveis)."""

    def __init__(self) -> None:
        fdir = ROOT / "build/fonts"
        base_sg = skia.Typeface.MakeFromFile(str(fdir / "SpaceGrotesk.ttf"))
        axes = base_sg.getVariationDesignParameters()
        tag = axes[0].tag if axes else None

        def sg_weight(w: float) -> skia.Typeface:
            if tag is None:
                return base_sg
            coord = skia.FontArguments.VariationPosition.Coordinate(tag, w)
            coords = skia.FontArguments.VariationPosition.Coordinates([coord])
            fa = skia.FontArguments()
            fa.setVariationDesignPosition(skia.FontArguments.VariationPosition(coords))
            cloned = base_sg.makeClone(fa)
            return cloned if cloned is not None else base_sg

        self.tf = {
            "display": sg_weight(560.0),
            "body": sg_weight(410.0),
            "body_light": sg_weight(335.0),
            "body_bold": sg_weight(540.0),
            "serif_italic": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond-Italic.ttf")),
        }
        self._fonts: dict[tuple[str, float], skia.Font] = {}
        self._wrap_cache: dict[tuple[str, str, float, float, float], list[str]] = {}
        self._char_x_cache: dict[tuple[str, str, float], list[float]] = {}
        self._line_w_cache: dict[tuple[str, str, float, float], float] = {}

    def font(self, kind: str, size: float) -> skia.Font:
        key = (kind, round(size, 1))
        if key not in self._fonts:
            tf = self.tf.get(kind, self.tf["body"])
            f = skia.Font(tf, size)
            f.setHinting(skia.FontHinting.kNone)
            f.setLinearMetrics(True)
            f.setSubpixel(True)
            f.setEdging(skia.Font.Edging.kAntiAlias)
            self._fonts[key] = f
        return self._fonts[key]

    def measure(self, text: str, kind: str, size: float, tracking: float = 0.0) -> float:
        key = (text, kind, round(size, 1), round(tracking, 2))
        if key in self._line_w_cache:
            return self._line_w_cache[key]
        f = self.font(kind, size)
        w = float(f.measureText(text))
        if tracking and len(text) > 1:
            w += tracking * (len(text) - 1)
        self._line_w_cache[key] = w
        return w

    def _char_offsets(self, text: str, kind: str, size: float) -> list[float]:
        key = (text, kind, round(size, 1))
        if key not in self._char_x_cache:
            f = self.font(kind, size)
            self._char_x_cache[key] = [float(f.measureText(text[:i])) for i in range(len(text) + 1)]
        return self._char_x_cache[key]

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
                out.append("")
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
                  alpha: float = 1.0, align: str = "center",
                  tracking: float = 0.0, blur_sigma: float = 0.0) -> None:
        if alpha <= 0.004 or not text:
            return
        f = self.font(kind, size)
        w = self.measure(text, kind, size, tracking)
        x0 = x - w * 0.5 if align == "center" else (x - w if align == "right" else x)

        sp = skia.Paint(Color=skcol((6, 8, 12), 0.52 * alpha), AntiAlias=True)
        p = skia.Paint(Color=skcol(color, alpha), AntiAlias=True)
        if blur_sigma > 0.25:
            mf = skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, float(blur_sigma))
            sp.setMaskFilter(mf)
            p.setMaskFilter(mf)

        self._emit(canvas, text, x0 + 1.2, y + 2.0, f, sp, tracking)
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
                cx += float(font.measureText(ch)) + tracking

    def draw_sub_label(self, canvas: skia.Canvas, prefix: str, sym: str, sub: str,
                       cx: float, y: float, kind: str, size: float,
                       color: tuple[int, int, int], alpha: float = 1.0) -> None:
        """Desenha rótulo com índice inferior rigoroso (ex.: Quente T_H ou Frio T_C)."""
        if alpha <= 0.004:
            return
        sub_sz = size * 0.68
        w1 = self.measure(prefix, kind, size) if prefix else 0.0
        w2 = self.measure(sym, kind, size)
        w3 = self.measure(sub, kind, sub_sz)
        tot = w1 + w2 + w3 + 1.0
        x0 = cx - tot * 0.5
        if prefix:
            self.draw_line(canvas, prefix, x0, y, kind, size, color, alpha=alpha, align="left")
        self.draw_line(canvas, sym, x0 + w1, y, kind, size, color, alpha=alpha, align="left")
        self.draw_line(canvas, sub, x0 + w1 + w2 + 1.0, y + size * 0.24, kind, sub_sz, color, alpha=alpha, align="left")

    def draw_sci_age(self, canvas: skia.Canvas, cx: float, y: float,
                     label_prefix: str, mantissa: str, exp: int | None,
                     suffix: str, size: float, color: tuple[int, int, int],
                     alpha: float = 1.0) -> None:
        """Desenha notação científica legível com expoente em sobrescrito (e.g. 3,8 × 10^9 anos)."""
        if alpha <= 0.004:
            return
        kind = "body"
        if exp is None:
            self.draw_line(canvas, f"{label_prefix}{mantissa}{suffix}", cx, y, kind, size, color, alpha=alpha, align="center", tracking=1.6)
            return
        p1 = f"{label_prefix}{mantissa} × 10"
        p_exp = str(exp)
        p2 = suffix
        exp_sz = size * 0.66
        w1 = self.measure(p1, kind, size, tracking=1.2)
        we = self.measure(p_exp, kind, exp_sz)
        w2 = self.measure(p2, kind, size, tracking=1.2)
        x0 = cx - (w1 + we + w2 + 2.0) * 0.5
        self.draw_line(canvas, p1, x0, y, kind, size, color, alpha=alpha, align="left", tracking=1.2)
        self.draw_line(canvas, p_exp, x0 + w1 + 1.0, y - size * 0.38, kind, exp_sz, color, alpha=alpha, align="left")
        self.draw_line(canvas, p2, x0 + w1 + we + 2.0, y, kind, size, color, alpha=alpha, align="left", tracking=1.2)

    def draw_kinetic_block(self, canvas: skia.Canvas, text: str, cx: float, y: float,
                           kind: str, size: float, max_width: float,
                           alpha: float, reveal_t: float, total_reveal_dur: float,
                           mode: str = "char_glide", align: str = "center",
                           color: tuple[int, int, int] = BODY_INK,
                           line_height: float = 1.38) -> float:
        if alpha <= 0.004:
            return 0.0
        lines = self.wrap(text, kind, size, max_width)
        step = size * line_height
        tot_h = len(lines) * step
        y_start = y - tot_h * 0.5 + size * 0.85

        if mode == "char_glide":
            total_chars = max(1, sum(len(ln) for ln in lines))
            eff_dur = max(1.4, min(total_reveal_dur * 0.42, total_chars / 22.0))
            cursor = (clamp01(reveal_t / eff_dur)) * (total_chars + 4.0)
            f = self.font(kind, size)
            c_acc = 0
            for li, ln in enumerate(lines):
                if not ln:
                    continue
                ly = y_start + li * step
                lw = self.measure(ln, kind, size)
                x0 = cx - lw * 0.5 if align == "center" else (cx - lw if align == "right" else cx)
                line_start = c_acc
                line_end = c_acc + len(ln)
                c_acc = line_end

                if cursor <= line_start:
                    continue
                if cursor >= line_end + 4.0:
                    self.draw_line(canvas, ln, cx, ly, kind, size, color, alpha=alpha, align=align)
                    continue

                settled = max(0, int(math.floor(cursor - 4.0)) - line_start)
                if settled > 0:
                    pref = ln[:settled]
                    sp = skia.Paint(Color=skcol((6, 8, 12), 0.52 * alpha), AntiAlias=True)
                    p = skia.Paint(Color=skcol(color, alpha), AntiAlias=True)
                    canvas.drawString(pref, x0 + 1.2, ly + 2.0, f, sp)
                    canvas.drawString(pref, x0, ly, f, p)

                tail_end = min(len(ln), int(math.ceil(cursor)) - line_start)
                offsets = self._char_offsets(ln, kind, size)
                for ci in range(settled, tail_end):
                    ch = ln[ci]
                    u = clamp01((cursor - (line_start + ci)) / 3.8)
                    eu = ease(u)
                    glow_u = math.sin(u * math.pi)
                    ch_col = (
                        int(color[0] + (GOLD[0] - color[0]) * 0.45 * glow_u),
                        int(color[1] + (GOLD[1] - color[1]) * 0.45 * glow_u),
                        int(color[2] + (GOLD[2] - color[2]) * 0.45 * glow_u),
                    )
                    ox = offsets[ci]
                    dy = (1.0 - eu) * 7.0
                    ca = alpha * eu
                    if ca > 0.01:
                        canvas.drawString(ch, x0 + ox + 1.2, ly + dy + 2.0, f,
                                          skia.Paint(Color=skcol((6, 8, 12), 0.50 * ca), AntiAlias=True))
                        canvas.drawString(ch, x0 + ox, ly + dy, f,
                                          skia.Paint(Color=skcol(ch_col, ca), AntiAlias=True))
            return tot_h

        elif mode == "phrase_cascade":
            phrases = [s.strip() for s in re.split(r"(?<=[,.;:—\n])\s+", text.strip()) if s.strip()]
            n_ph = max(1, len(phrases))
            eff_dur = max(1.2, total_reveal_dur * 0.44)
            char_to_ph: list[int] = []
            for pi, ph in enumerate(phrases):
                for _ in re.sub(r"\s+", "", ph):
                    char_to_ph.append(pi)
            f = self.font(kind, size)
            c_idx = 0
            for li, ln in enumerate(lines):
                if not ln:
                    continue
                ly = y_start + li * step
                lw = self.measure(ln, kind, size)
                x0 = cx - lw * 0.5 if align == "center" else cx
                words = ln.split(" ")
                wx = 0.0
                for word in words:
                    ph_i = char_to_ph[min(c_idx, len(char_to_ph) - 1)] if char_to_ph else 0
                    c_idx += len(word)
                    t_ph = (ph_i / max(1, n_ph)) * eff_dur
                    u = ease((reveal_t - t_ph) / 0.65)
                    if u > 0.01:
                        dy = (1.0 - u) * 14.0
                        wa = alpha * u
                        canvas.drawString(word, x0 + wx + 1.2, ly + dy + 2.0, f,
                                          skia.Paint(Color=skcol((6, 8, 12), 0.52 * wa), AntiAlias=True))
                        canvas.drawString(word, x0 + wx, ly + dy, f,
                                          skia.Paint(Color=skcol(color, wa), AntiAlias=True))
                    wx += self.measure(word + " ", kind, size)
            return tot_h

        elif mode == "blur_reveal":
            paras_idx: list[int] = []
            p_cur = 0
            for ln in lines:
                if ln == "":
                    p_cur += 1
                    paras_idx.append(-1)
                else:
                    paras_idx.append(p_cur)
            n_p = p_cur + 1
            eff_dur = max(1.0, total_reveal_dur * 0.42)
            for li, ln in enumerate(lines):
                if not ln:
                    continue
                pi = paras_idx[li]
                t_p = (pi / max(1, n_p)) * eff_dur
                u = ease((reveal_t - t_p) / 0.85)
                if u > 0.01:
                    sigma = (1.0 - u) * 5.5
                    dy = (1.0 - u) * 10.0
                    self.draw_line(canvas, ln, cx, y_start + li * step + dy, kind, size, color,
                                   alpha=alpha * u, align=align, blur_sigma=sigma)
            return tot_h

        else:  # "line_curtain"
            n_non = max(1, sum(1 for ln in lines if ln))
            eff_dur = max(1.1, total_reveal_dur * 0.44)
            k = 0
            for li, ln in enumerate(lines):
                if not ln:
                    continue
                t_l = (k / n_non) * eff_dur
                u = ease((reveal_t - t_l) / 0.72)
                k += 1
                if u <= 0.01:
                    continue
                ly = y_start + li * step
                lw = self.measure(ln, kind, size) + 24.0
                x0 = cx - lw * 0.5 if align == "center" else cx
                canvas.save()
                canvas.clipRect(skia.Rect.MakeXYWH(x0, ly - size * 1.1, lw * u, size * 1.5))
                self.draw_line(canvas, ln, cx, ly, kind, size, color, alpha=alpha * u, align=align)
                canvas.restore()
                if 0.05 < u < 0.96:
                    gx = x0 + lw * u
                    draw_rule(canvas, gx, ly - size * 0.75, gx, ly + 4, GOLD, width=1.8, alpha=0.55 * alpha)
            return tot_h


def _pil_to_skia(im: Image.Image) -> tuple[skia.Image, np.ndarray]:
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.uint8).copy()
    a = arr[..., 3:4].astype(np.float32) / 255.0
    arr[..., :3] = (arr[..., :3].astype(np.float32) * a).astype(np.uint8)
    s_img = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)
    return s_img, arr


def _feather_edge_alpha(w: int, h: int, margin_frac: float = 0.075) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = np.minimum(xx / max(1.0, w * margin_frac), (w - 1 - xx) / max(1.0, w * margin_frac))
    ny = np.minimum(yy / max(1.0, h * margin_frac), (h - 1 - yy) / max(1.0, h * margin_frac))
    m = np.clip(np.minimum(nx, ny), 0.0, 1.0)
    return m * m * (3.0 - 2.0 * m)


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
            g = ImageEnhance.Contrast(g).enhance(1.05)
            col = ImageOps.colorize(g, black=(22, 20, 18), mid=(132, 121, 106),
                                    white=(218, 207, 188)).convert("RGBA")
            arr = np.asarray(col, dtype=np.float32)
            arr[..., 3] *= _feather_edge_alpha(col.width, col.height, 0.085)
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")

        elif mode == "etching_dark":
            g = ImageOps.grayscale(im.convert("RGB"))
            g = ImageOps.autocontrast(g, cutoff=0.5)
            arr_g = np.asarray(g, dtype=np.float32)
            ink = np.clip((232.0 - arr_g) / 170.0, 0.0, 1.0)
            ink = np.power(ink, 0.85) * _feather_edge_alpha(g.width, g.height, 0.03)
            rgba = np.zeros((g.height, g.width, 4), dtype=np.uint8)
            rgba[..., 0] = 236
            rgba[..., 1] = 228
            rgba[..., 2] = 212
            rgba[..., 3] = np.clip(ink * 255.0, 0, 255).astype(np.uint8)
            im = Image.fromarray(rgba, mode="RGBA")

        elif mode == "sig_light":
            rgba_orig = np.asarray(im.convert("RGBA"), dtype=np.float32)
            a_orig = rgba_orig[..., 3] / 255.0
            lum = 0.299 * rgba_orig[..., 0] + 0.587 * rgba_orig[..., 1] + 0.114 * rgba_orig[..., 2]
            if float(np.min(a_orig)) < 0.9:
                alpha_mask = np.clip(a_orig * (255.0 - lum * 0.45), 0.0, 255.0).astype(np.uint8)
            else:
                alpha_mask = np.clip((225.0 - lum) * (255.0 / 150.0), 0.0, 255.0).astype(np.uint8)
            rgba = np.zeros((lum.shape[0], lum.shape[1], 4), dtype=np.uint8)
            rgba[..., 0] = 242
            rgba[..., 1] = 235
            rgba[..., 2] = 222
            rgba[..., 3] = alpha_mask
            im = Image.fromarray(rgba, mode="RGBA")

        else:
            rgba = im.convert("RGBA")
            arr = np.asarray(rgba, dtype=np.float32)
            b_edge = float(np.concatenate([arr[0, :, :3], arr[-1, :, :3], arr[:, 0, :3], arr[:, -1, :3]], axis=0).mean())
            if b_edge > 185.0:
                arr[..., :3] *= 0.88
                arr[..., 3] *= _feather_edge_alpha(rgba.width, rgba.height, 0.075)
            else:
                arr[..., 3] *= _feather_edge_alpha(rgba.width, rgba.height, 0.025)
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")

        res = _pil_to_skia(im)
        with self._lock:
            if key not in self._cache:
                self._cache[key] = res
            return self._cache[key][0]


def draw_hero(canvas: skia.Canvas, img: skia.Image,
              cx: float, cy: float, max_w: float, max_h: float,
              alpha: float = 1.0, progress: float = 1.0, fx: str = "curtain_v",
              zoom: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0,
              rot_deg: float = 0.0, crop: tuple[float, float, float, float] | None = None,
              circle_mask: bool = False, border_col: tuple[int, int, int] = GOLD,
              highlight: tuple[float, float, float, float] | None = None,
              hi_alpha: float = 0.0, is_etching: bool = False) -> tuple[float, float, float, float]:
    p_e = ease(progress)
    if alpha <= 0.005 or p_e <= 0.005:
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

    paint = skia.Paint(Alphaf=alpha)
    if fx == "blur_develop" and p_e < 0.99:
        sig = (1.0 - p_e) * 8.0
        if sig > 0.25:
            paint.setImageFilter(skia.ImageFilters.Blur(sig, sig))

    canvas.save()
    if circle_mask or fx == "iris":
        rad = min(dw, dh) * 0.5 * p_e
        clip = skia.Path()
        clip.addCircle(cx, cy, max(1.0, rad))
        canvas.clipPath(clip, doAntiAlias=True)
    elif fx == "curtain_v":
        w_half = dw * 0.5 * p_e + 4.0
        canvas.clipRect(skia.Rect.MakeXYWH(cx - w_half, y0 - 4, w_half * 2.0, dh + 8))
    elif fx == "curtain_h":
        h_half = dh * 0.5 * p_e + 4.0
        canvas.clipRect(skia.Rect.MakeXYWH(x0 - 4, cy - h_half, dw + 8, h_half * 2.0))
    elif fx == "slats":
        n_slats = 5
        sh_b = dh / n_slats
        clip = skia.Path()
        for si in range(n_slats):
            su = ease((progress - si * 0.10) / 0.60)
            if su > 0.01:
                clip.addRect(skia.Rect.MakeXYWH(x0 - 2, y0 + si * sh_b - 1, (dw + 4) * su, sh_b + 2))
        canvas.clipPath(clip, doAntiAlias=True)
    elif fx == "tilt_rise":
        s_x = 0.90 + 0.10 * p_e
        s_y = 0.95 + 0.05 * p_e
        canvas.translate(cx, cy + (1.0 - p_e) * 24.0)
        canvas.scale(s_x, s_y)
        canvas.skew((1.0 - p_e) * 0.032, -(1.0 - p_e) * 0.018)
        canvas.translate(-cx, -cy)
    elif fx == "card_slide":
        dx = (1.0 - p_e) * 36.0
        canvas.translate(dx, (1.0 - p_e) * 14.0)
        canvas.skew((1.0 - p_e) * 0.045, 0.0)
    else:
        canvas.clipRRect(skia.RRect.MakeRectXY(rect, 10, 10), doAntiAlias=True)

    if abs(rot_deg) > 0.01:
        canvas.rotate(rot_deg, cx, cy)
    zw, zh = dw * zoom, dh * zoom
    zrect = skia.Rect.MakeXYWH(cx - zw * 0.5 + pan_x, cy - zh * 0.5 + pan_y, zw, zh)
    canvas.drawImageRect(img, skia.Rect.MakeXYWH(sx0, sy0, sw, sh), zrect, samp, paint)
    canvas.restore()

    if highlight is not None and hi_alpha > 0.01 and not circle_mask:
        hx0, hy0, hx1, hy1 = highlight
        hrect = skia.Rect.MakeXYWH(x0 + hx0 * dw, y0 + hy0 * dh, (hx1 - hx0) * dw, (hy1 - hy0) * dh)
        draw_rule(canvas, hrect.left() - 8, hrect.top(), hrect.left() - 8, hrect.bottom(),
                  ACCENT, width=3.5, alpha=hi_alpha * alpha)
        draw_rule(canvas, hrect.left(), hrect.bottom() + 6, hrect.right(), hrect.bottom() + 6,
                  GOLD, width=2.0, alpha=0.65 * hi_alpha * alpha)

    if (circle_mask or fx == "iris") and p_e > 0.05:
        rad = min(dw, dh) * 0.5 * p_e
        canvas.drawCircle(cx, cy, rad, skia.Paint(Color=skcol(border_col, 0.28 * alpha),
                                                 Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))
    elif not is_etching and fx not in ("tilt_rise", "card_slide") and p_e > 0.92:
        rr = skia.RRect.MakeRectXY(rect, 10, 10)
        canvas.drawRRect(rr, skia.Paint(Color=skcol(border_col, 0.16 * alpha * p_e),
                                        Style=skia.Paint.kStroke_Style, StrokeWidth=1.2, AntiAlias=True))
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


def _gear_path(cx: float, cy: float, r_outer: float, r_root: float,
               n_teeth: int, phase_rad: float) -> skia.Path:
    path = skia.Path()
    steps = n_teeth * 4
    for k in range(steps):
        ang = phase_rad + (k / steps) * math.pi * 2.0
        sub = k % 4
        r = r_outer if sub in (1, 2) else r_root
        px, py = cx + r * math.cos(ang), cy + r * math.sin(ang)
        if k == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)
    path.close()
    return path


def _heart_path(cx: float, cy: float, scale: float) -> skia.Path:
    """Coração esquemático simétrico para o Outro (SC21)."""
    path = skia.Path()
    s = scale
    path.moveTo(cx, cy + 0.58 * s)
    path.cubicTo(cx - 0.85 * s, cy + 0.05 * s, cx - 0.92 * s, cy - 0.62 * s, cx - 0.42 * s, cy - 0.62 * s)
    path.cubicTo(cx - 0.14 * s, cy - 0.62 * s, cx, cy - 0.34 * s, cx, cy - 0.25 * s)
    path.cubicTo(cx, cy - 0.34 * s, cx + 0.14 * s, cy - 0.62 * s, cx + 0.42 * s, cy - 0.62 * s)
    path.cubicTo(cx + 0.92 * s, cy - 0.62 * s, cx + 0.85 * s, cy + 0.05 * s, cx, cy + 0.58 * s)
    path.close()
    return path


def _draw_cpu_wave(canvas: skia.Canvas, x0: float, y_mid: float, width: float, amp: float,
                   t: float, period_s: float, color: tuple[int, int, int], alpha: float) -> None:
    """Desenha onda quadrangular nítida de sinal de relógio de CPU a deslizar em tempo real."""
    if alpha <= 0.005:
        return
    n_cycles = 5.0
    dx = width / n_cycles
    shift = ((t / period_s) % 1.0) * dx
    path = skia.Path()
    cur_x = x0
    # Avalia nível alto/baixo por transição ortogonal limpa
    steps = int(width / 4.0)
    for k in range(steps + 1):
        px = x0 + (k / steps) * width
        phase = ((px - x0 + shift) / dx) % 1.0
        lvl = -amp if phase < 0.5 else amp
        if k == 0:
            path.moveTo(px, y_mid + lvl)
        else:
            prev_phase = (((x0 + ((k - 1) / steps) * width) - x0 + shift) / dx) % 1.0
            prev_lvl = -amp if prev_phase < 0.5 else amp
            if abs(lvl - prev_lvl) > 1.0:
                path.lineTo(px, y_mid + prev_lvl)
            path.lineTo(px, y_mid + lvl)
    canvas.save()
    canvas.clipRect(skia.Rect.MakeXYWH(x0, y_mid - amp - 12, width, amp * 2 + 24))
    canvas.drawPath(path, skia.Paint(Color=skcol(color, 0.88 * alpha),
                                     Style=skia.Paint.kStroke_Style, StrokeWidth=2.6, AntiAlias=True))
    canvas.restore()


# ── SC03 Morphing Contínuo: 5 contornos ordenados no sentido horário (64 pts) ──
def _sample_morph_shapes() -> np.ndarray:
    n = 64
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) - math.pi * 0.5
    p0 = np.stack([0.78 * np.cos(th) + 0.06 * np.cos(3.0 * th), 0.34 * np.sin(th) + 0.03 * np.sin(5.0 * th)], axis=-1)
    r1 = 0.62 + 0.08 * np.cos(4.0 * th) + 0.05 * np.sin(7.0 * th)
    p1 = np.stack([r1 * np.cos(th), r1 * 0.92 * np.sin(th)], axis=-1)

    medusa_pts = [
        (0.00, -0.78), (0.32, -0.70), (0.60, -0.45), (0.70, -0.14),
        (0.56, 0.04), (0.36, 0.02), (0.34, 0.48), (0.24, 0.76),
        (0.14, 0.42), (0.04, 0.80), (-0.06, 0.42), (-0.18, 0.78),
        (-0.28, 0.44), (-0.38, 0.02), (-0.58, 0.04), (-0.70, -0.16),
        (-0.58, -0.46), (-0.30, -0.70),
    ]
    quad_pts = [
        (0.55, -0.34), (0.74, -0.26), (0.78, -0.14), (0.60, -0.06),
        (0.46, 0.14), (0.50, 0.54), (0.36, 0.56), (0.32, 0.22),
        (0.02, 0.20), (-0.28, 0.24), (-0.26, 0.56), (-0.42, 0.56),
        (-0.46, 0.16), (-0.64, 0.10), (-0.82, 0.18), (-0.64, -0.02),
        (-0.32, -0.20), (0.08, -0.24), (0.36, -0.24),
    ]
    human_pts = [
        (0.00, -0.84), (0.12, -0.76), (0.12, -0.60), (0.06, -0.52),
        (0.32, -0.44), (0.48, -0.04), (0.40, 0.02), (0.24, -0.26),
        (0.18, 0.08), (0.22, 0.46), (0.22, 0.84), (0.10, 0.84),
        (0.03, 0.24), (0.00, 0.18), (-0.03, 0.24), (-0.10, 0.84),
        (-0.22, 0.84), (-0.22, 0.46), (-0.18, 0.08), (-0.24, -0.26),
        (-0.40, 0.02), (-0.48, -0.04), (-0.32, -0.44), (-0.06, -0.52),
        (-0.12, -0.60), (-0.12, -0.76),
    ]

    def resample_closed(poly: list[tuple[float, float]]) -> np.ndarray:
        arr = np.array(poly, dtype=np.float32)
        nxt = np.roll(arr, -1, axis=0)
        d = np.linalg.norm(nxt - arr, axis=1)
        cum = np.concatenate([[0.0], np.cumsum(d)])
        tot = cum[-1]
        ts = np.linspace(0.0, tot, n, endpoint=False)
        px = np.interp(ts, cum, np.append(arr[:, 0], arr[0, 0]))
        py = np.interp(ts, cum, np.append(arr[:, 1], arr[0, 1]))
        return np.stack([px, py], axis=-1)

    return np.stack([p0, p1, resample_closed(medusa_pts), resample_closed(quad_pts), resample_closed(human_pts)], axis=0)


MORPH_SHAPES = _sample_morph_shapes()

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

    def draw_world_bg(self, canvas: skia.Canvas, timeline: list[dict], idx: int,
                      sc: dict, t: float, local: float, dur: float,
                      bg_surf: skia.Surface | None = None) -> None:
        curr_bg = sc["bg"]
        trans_w = 1.4
        if idx > 0 and local < trans_w:
            prev_bg, morph = timeline[idx - 1]["bg"], 0.5 + 0.5 * (local / trans_w)
        elif idx + 1 < len(timeline) and local > dur - trans_w:
            prev_bg, morph = curr_bg, 0.5 * ((local - (dur - trans_w)) / trans_w)
            curr_bg = timeline[idx + 1]["bg"]
        else:
            prev_bg, morph = curr_bg, 0.0

        if bg_surf is not None:
            bw, bh = bg_surf.width(), bg_surf.height()
            draw_morph_bg(bg_surf.getCanvas(), self.shaders["world"], bw, bh, t, prev_bg, curr_bg, morph)
            bg_img = bg_surf.makeImageSnapshot()
            canvas.drawImageRect(
                bg_img, skia.Rect.MakeWH(bw, bh), skia.Rect.MakeWH(W, H),
                skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(),
            )
        else:
            draw_morph_bg(canvas, self.shaders["world"], W, H, t, prev_bg, curr_bg, morph)

    def draw_top_title(self, canvas: skia.Canvas, num: int, title: str,
                       local: float, dur: float) -> None:
        if not title:
            return
        tx, align = TITLE_ANCHORS.get(num, (96.0, "left"))
        a = min(ease(local / 0.55), ease((dur - local) / 0.45))
        if a <= 0.005:
            return
        slide = (1.0 - ease(local / 0.60)) * (-22.0 if align == "left" else (22.0 if align == "right" else 0.0))
        rw = 58.0 * ease(local / 0.50)
        if align == "left":
            draw_rule(canvas, tx, 56, tx + rw, 56, ACCENT, width=3.2, alpha=a)
        elif align == "right":
            draw_rule(canvas, tx - rw, 56, tx, 56, ACCENT, width=3.2, alpha=a)
        else:
            draw_rule(canvas, tx - rw * 0.5, 56, tx + rw * 0.5, 56, ACCENT, width=3.2, alpha=a)
        self.tb.draw_line(canvas, title, tx + slide, 108, "display", 40, IVORY, alpha=a, align=align)

    def draw_beat(self, canvas: skia.Canvas, sc: dict, beat_idx: int,
                  local: float, dur: float, cx: float, cy: float, max_w: float,
                  size: float = 30.0, mode: str = "char_glide", kind: str = "body",
                  color: tuple[int, int, int] = BODY_INK) -> None:
        t0, t1, txt = sc["beats"][beat_idx]
        a = seg_alpha(local, t0, t1, dur, fi=0.40, fo=0.45)
        if a <= 0.005:
            return
        self.tb.draw_kinetic_block(
            canvas, txt, cx, cy, kind, size, max_w,
            alpha=a, reveal_t=max(0.0, local - t0),
            total_reveal_dur=max(1.8, t1 - t0),
            mode=mode, align="center", color=color,
        )

    def draw_footer(self, canvas: skia.Canvas, sc: dict, local: float, dur: float) -> None:
        """Mostra apenas a referência da imagem/animação actualmente visível no ecrã."""
        for t0, t1, txt in sc.get("footers", []):
            if t0 <= local < t1 + 0.05 and txt:
                a_f = min(ease((local - t0) / 0.35), ease((t1 - local) / 0.35))
                if a_f > 0.01:
                    self.tb.draw_line(canvas, txt, 960, 1046, "body_light", 14.0, MUTED,
                                      alpha=0.68 * a_f, align="center")
                break

    def render_scene(self, canvas: skia.Canvas, timeline: list[dict], idx: int, t: float,
                     bg_surf: skia.Surface | None = None) -> None:
        sc = timeline[idx]
        local = t - sc["start"]
        dur = sc["dur"]
        self.draw_world_bg(canvas, timeline, idx, sc, t, local, dur, bg_surf=bg_surf)
        fn = getattr(self, f"sc_{sc['id']}")
        fn(canvas, sc, t, local, dur)
        self.draw_footer(canvas, sc, local, dur)

    # ── SC01: Intro ──
    def sc_SC01_intro(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        cx, cy = W * 0.5, H * 0.5 - 12.0
        a_f = min(ease(local / 0.8), ease((dur - local) / 0.65))
        conv = 1.0 + (1.0 - ease(local / 3.2)) * 0.28
        for idx, (rad, spd, col, deg) in enumerate((
            (380, 0.14, GOLD, 240), (285, -0.22, ACCENT, 195), (195, 0.34, COLD, 220),
        )):
            r = rad * conv
            ang = local * spd + idx * 1.15
            p = skia.Paint(Color=skcol(col, 0.32 * a_f), Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True)
            canvas.drawArc(skia.Rect.MakeXYWH(cx - r, cy - r, r * 2, r * 2), math.degrees(ang), deg, False, p)
            canvas.drawCircle(cx + r * math.cos(ang), cy + r * math.sin(ang), 4.5, skia.Paint(Color=skcol(col, 0.80 * a_f), AntiAlias=True))

        rw = 110.0 * ease((local - 0.35) / 0.75)
        draw_rule(canvas, cx - rw * 0.5, cy - 68, cx + rw * 0.5, cy - 68, ACCENT, width=3.2, alpha=a_f)
        self.tb.draw_kinetic_block(
            canvas, "Conquistar o tempo", cx, cy + 8, "display", 74.0, 1200,
            alpha=a_f, reveal_t=max(0.0, local - 0.30), total_reveal_dur=4.0,
            mode="char_glide", align="center", color=IVORY,
        )

    # ── SC02: Início do tempo — Notação científica × 10⁹ anos até formação da Terra (4,5 × 10⁹ anos) ──
    def sc_SC02_inicio(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 2, sc["title"], local, dur)
        u = clamp01(local / dur)
        cx, cy, rad = 1290.0, 505.0, 375.0
        p1 = seg_alpha(local, 0.0, 5.8, dur, fi=0.6, fo=0.8)
        p2 = seg_alpha(local, 5.2, 11.4, dur, fi=0.8, fo=0.8)
        p3 = seg_alpha(local, 10.6, dur, dur, fi=0.8, fo=0.6)

        canvas.save()
        clip = skia.Path()
        clip.addCircle(cx, cy, rad)
        canvas.clipPath(clip, doAntiAlias=True)
        samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        for fn, a, cbox in (
            ("cmb.jpg", p1, (0.08, 0.08, 0.92, 0.92)),
            ("carina_nebula.jpg", p2, (0.05, 0.05, 0.95, 0.95)),
            ("earth.jpg", p3, None),
        ):
            if a <= 0.01:
                continue
            im = self.assets.get(fn, "natural")
            iw, ih = float(im.width()), float(im.height())
            sx0, sy0, sw, sh = (0.0, 0.0, iw, ih) if cbox is None else (
                cbox[0]*iw, cbox[1]*ih, (cbox[2]-cbox[0])*iw, (cbox[3]-cbox[1])*ih
            )
            z = 1.02 + 0.06 * u
            sc_i = max((rad * 2 * z) / sw, (rad * 2 * z) / sh)
            dw, dh = sw * sc_i, sh * sc_i
            canvas.drawImageRect(im, skia.Rect.MakeXYWH(sx0, sy0, sw, sh),
                                 skia.Rect.MakeXYWH(cx - dw * 0.5, cy - dh * 0.5, dw, dh),
                                 samp, skia.Paint(Alphaf=a))
        canvas.restore()
        canvas.drawCircle(cx, cy, rad, skia.Paint(Color=skcol(GOLD, 0.34), Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True))

        # 13,8 × 10⁹ anos -> 4,5 × 10⁹ anos (continua em SC03 até o presente!)
        age_y = 13.8e9 - (13.8e9 - 4.5e9) * ease(u)
        mant = f"{age_y / 1e9:.1f}".replace(".", ",")
        self.tb.draw_sci_age(canvas, cx, cy + rad + 52, "PASSADO · HÁ ", mant, 9, " ANOS", 17, GOLD)

        self.draw_beat(canvas, sc, 0, local, dur, cx=450, cy=640, max_w=660, size=32, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=450, cy=400, max_w=660, size=32, mode="phrase_cascade")

    # ── SC03: Vida — Morfogénese + Contador contínuo 3,8 × 10⁹ anos -> Tempo presente ──
    def sc_SC03_vida(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 3, sc["title"], local, dur)
        cx, cy, rad_s = 560.0, 510.0, 305.0
        stage_pos = clamp01(local / (dur * 0.92)) * 4.0
        i0 = min(3, int(math.floor(stage_pos)))
        i1 = i0 + 1
        w = ease(stage_pos - i0)
        pts = (1.0 - w) * MORPH_SHAPES[i0] + w * MORPH_SHAPES[i1]

        sx = cx + pts[:, 0] * rad_s
        sy = cy + pts[:, 1] * rad_s
        path = skia.Path()
        path.moveTo(float(0.5 * (sx[-1] + sx[0])), float(0.5 * (sy[-1] + sy[0])))
        for k in range(len(sx)):
            kn = (k + 1) % len(sx)
            path.quadTo(float(sx[k]), float(sy[k]), float(0.5 * (sx[k] + sx[kn])), float(0.5 * (sy[k] + sy[kn])))
        path.close()

        a_bio = min(ease(local / 0.6), ease((dur - local) / 0.5))
        c_t = stage_pos / 4.0
        bio_col = (
            int(COLD[0] + (GOLD[0] - COLD[0]) * clamp01(c_t * 1.4)),
            int(COLD[1] + (GOLD[1] - COLD[1]) * clamp01(c_t * 1.4)),
            int(COLD[2] + (GOLD[2] - COLD[2]) * clamp01(c_t * 1.4)),
        )
        if c_t > 0.7:
            k_h = (c_t - 0.7) / 0.3
            bio_col = (int(bio_col[0] + (IVORY[0] - bio_col[0]) * k_h),
                       int(bio_col[1] + (IVORY[1] - bio_col[1]) * k_h),
                       int(bio_col[2] + (IVORY[2] - bio_col[2]) * k_h))

        canvas.drawPath(path, skia.Paint(Color=skcol(bio_col, 0.14 * a_bio), AntiAlias=True))
        canvas.drawPath(path, skia.Paint(Color=skcol(bio_col, 0.88 * a_bio),
                                         Style=skia.Paint.kStroke_Style, StrokeWidth=2.6, AntiAlias=True))

        a_s0 = clamp01(1.0 - max(0.0, stage_pos - 0.4) / 0.7) * a_bio
        if a_s0 > 0.02:
            fp = skia.Path()
            fp.moveTo(cx - 240, cy)
            for k in range(1, 18):
                fp.lineTo(cx - 240 - k * 9.0, cy + math.sin(k * 0.55 - local * 5.0) * 18.0)
            canvas.drawPath(fp, skia.Paint(Color=skcol(COLD, 0.75 * a_s0),
                                           Style=skia.Paint.kStroke_Style, StrokeWidth=2.2, AntiAlias=True))
            canvas.drawOval(skia.Rect.MakeXYWH(cx - 82, cy - 32, 164, 64),
                            skia.Paint(Color=skcol(GOLD, 0.55 * a_s0), Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True))

        a_s1 = clamp01((stage_pos - 0.35) / 0.5) * clamp01(1.0 - max(0.0, stage_pos - 1.5) / 0.65) * a_bio
        if a_s1 > 0.02:
            canvas.drawCircle(cx, cy, 72, skia.Paint(Color=skcol(GOLD, 0.22 * a_s1), AntiAlias=True))
            canvas.drawCircle(cx, cy, 72, skia.Paint(Color=skcol(GOLD, 0.85 * a_s1), Style=skia.Paint.kStroke_Style, StrokeWidth=2.4, AntiAlias=True))
            canvas.drawCircle(cx + 12, cy - 8, 25, skia.Paint(Color=skcol(ACCENT, 0.65 * a_s1), AntiAlias=True))
            for ang in (0.4, 2.2, 4.1):
                mx, my = cx + 120 * math.cos(ang + local * 0.2), cy + 100 * math.sin(ang + local * 0.2)
                canvas.drawOval(skia.Rect.MakeXYWH(mx - 22, my - 10, 44, 20),
                                skia.Paint(Color=skcol(COLD, 0.72 * a_s1), Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True))

        a_s2 = clamp01((stage_pos - 1.4) / 0.5) * clamp01(1.0 - max(0.0, stage_pos - 2.55) / 0.6) * a_bio
        if a_s2 > 0.02:
            for ang in (-0.8, -0.35, 0.0, 0.35, 0.8):
                draw_rule(canvas, cx, cy - 105, cx + 120 * math.sin(ang), cy + 155, GOLD, 1.8, 0.55 * a_s2)

        a_s34 = clamp01((stage_pos - 2.45) / 0.55) * a_bio
        if a_s34 > 0.02:
            if stage_pos < 3.6:
                spine_p = skia.Path()
                spine_p.moveTo(cx - 135, cy - 20)
                spine_p.quadTo(cx + 10, cy - 68, cx + 160, cy - 62)
                canvas.drawPath(spine_p, skia.Paint(Color=skcol(ACCENT, 0.70 * a_s34 * (1.0 - clamp01((stage_pos - 3.1) / 0.6))),
                                                    Style=skia.Paint.kStroke_Style, StrokeWidth=2.6, AntiAlias=True))
            a_hum = clamp01((stage_pos - 3.2) / 0.6) * a_bio
            if a_hum > 0.02:
                draw_rule(canvas, cx, cy - 205, cx, cy + 48, GOLD, 2.4, 0.75 * a_hum)
                canvas.drawCircle(cx, cy - 216, 14, skia.Paint(Color=skcol(ACCENT, 0.85 * a_hum), AntiAlias=True))
                for side in (-1, 1):
                    draw_rule(canvas, cx, cy - 110, cx + side * 75, cy - 52, COLD, 1.8, 0.60 * a_hum)

        # Contador evolutivo contínuo em notação científica (3,8 × 10⁹ -> Presente) sincronizado aos 5 estágios
        labels = ["PROCARIOTA", "EUCARIOTA", "ORGANISMO SIMPLES", "VERTEBRADO", "HOMEM"]
        cur_lbl = labels[min(4, int(round(stage_pos)))]
        # Interpolação logarítmica suave pelos marcos reais da história da vida
        milestones = [(0.0, 3.8e9), (1.0, 2.0e9), (2.0, 6.0e8), (3.0, 3.5e8), (3.75, 3.0e5), (4.0, 1.0)]
        age_cur = 1.0
        for mk in range(len(milestones) - 1):
            s_a, v_a = milestones[mk]
            s_b, v_b = milestones[mk + 1]
            if s_a <= stage_pos <= s_b:
                frac = (stage_pos - s_a) / max(1e-4, s_b - s_a)
                age_cur = math.exp(math.log(v_a) * (1.0 - frac) + math.log(v_b) * frac)
                break
        if stage_pos >= 3.92:
            self.tb.draw_line(canvas, f"{cur_lbl} · TEMPO PRESENTE", cx, 858, "body", 16.5, GOLD, alpha=a_bio, align="center", tracking=2.2)
        else:
            exp_v = int(math.floor(math.log10(max(10.0, age_cur))))
            mant_v = age_cur / (10.0 ** exp_v)
            mant_s = f"{mant_v:.1f}".replace(".", ",")
            self.tb.draw_sci_age(canvas, cx, 858, f"{cur_lbl} · HÁ ", mant_s, exp_v, " ANOS", 16.5, GOLD, alpha=a_bio)

        draw_rule(canvas, cx - 220, 886, cx + 220, 886, MUTED, 1.2, 0.35 * a_bio)
        canvas.drawCircle(cx - 220 + (stage_pos / 4.0) * 440.0, 886, 5.5, skia.Paint(Color=skcol(ACCENT, a_bio), AntiAlias=True))

        self.draw_beat(canvas, sc, 0, local, dur, cx=1360, cy=400, max_w=700, size=34, mode="blur_reveal")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1360, cy=610, max_w=700, size=38, mode="char_glide")

    # ── SC04: Natureza ──
    def sc_SC04_natureza(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 4, sc["title"], local, dur)
        a1 = seg_alpha(local, 0.0, 8.4, dur)
        a2 = seg_alpha(local, 8.0, dur, dur)
        draw_hero(canvas, self.assets.get("figuier_1870.png", "warm_plate"),
                  1340, 540, 740, 760, alpha=a1, progress=(local / 1.0), fx="curtain_h",
                  zoom=1.0 + 0.05 * ease(local / 8.0))
        draw_hero(canvas, self.assets.get("biface_acheulean.jpg", "natural"),
                  580, 545, 780, 660, alpha=a2, progress=((local - 8.0) / 1.0), fx="iris",
                  circle_mask=True, zoom=1.0 + 0.05 * ease((local - 8.0) / 10.0))

        self.draw_beat(canvas, sc, 0, local, dur, cx=450, cy=500, max_w=640, size=33, mode="phrase_cascade")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1390, cy=520, max_w=680, size=30, mode="char_glide")

    # ── SC05: Escrita ──
    def sc_SC05_escrita(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 5, sc["title"], local, dur)
        seq = [
            ("lascaux_painting.jpg", "natural", 0.0, 4.8, 560, 520, "tilt_rise"),
            ("plimpton_322.jpg", "natural", 4.4, 9.4, 560, 535, "slats"),
            ("euclid_p_oxy_29.jpg", "warm_plate", 9.0, 14.0, 1340, 535, "blur_develop"),
            ("antikythera_1.jpg", "natural", 13.6, dur, 1340, 535, "iris"),
        ]
        for fn, md, t0, t1, cx, cy, fx in seq:
            a = seg_alpha(local, t0, t1, dur)
            draw_hero(canvas, self.assets.get(fn, md), cx, cy, 820, 600,
                      alpha=a, progress=(local - t0) / 0.85, fx=fx,
                      zoom=1.0 + 0.04 * ease((local - t0) / 4.2))
        if 9.4 <= local <= 13.6:
            ga = seg_alpha(local, 9.4, 13.6, dur) * 0.65
            canvas.drawCircle(1340, 535, 150, skia.Paint(Color=skcol(ACCENT, ga), Style=skia.Paint.kStroke_Style, StrokeWidth=2.2, AntiAlias=True))

        self.draw_beat(canvas, sc, 0, local, dur, cx=1380, cy=520, max_w=640, size=33, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=480, cy=540, max_w=640, size=33, mode="line_curtain")

    # ── SC06: Arquitectura — Stonehenge -> Homem de Vitrúvio INTEIRO (sem circle_mask!) -> Pont du Gard -> Villard -> Batalha -> Praga ──
    def sc_SC06_arquitectura(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 6, sc["title"], local, dur)
        a_sh = seg_alpha(local, 0.0, 4.8, dur)
        a_vit = seg_alpha(local, 4.4, 10.6, dur)
        draw_hero(canvas, self.assets.get("stonehenge.jpg", "natural"), 1240, 535, 920, 640,
                  alpha=a_sh, progress=local / 0.85, fx="slats", zoom=1.0 + 0.04 * ease(local / 4.5))
        draw_hero(canvas, self.assets.get("vitruvian_man.jpg", "natural"), 1240, 535, 620, 740,
                  alpha=a_vit, progress=(local - 4.4) / 0.9, fx="blur_develop",
                  crop=(0.03, 0.02, 0.97, 0.98), circle_mask=False, zoom=1.0 + 0.03 * ease((local - 4.4) / 6.0))

        seq = [
            ("pont_du_gard.jpg", "natural", 10.2, 13.9, 0.0, "curtain_v"),
            ("villard_perpetuum.jpg", "warm_plate", 13.5, 17.3, 1.0, "iris"),
            ("batalha_monastery.jpg", "natural", 16.9, 20.7, 0.0, "tilt_rise"),
            ("prague_clock.jpg", "natural", 20.3, dur, 0.0, "blur_develop"),
        ]
        for fn, md, t0, t1, spin, fx in seq:
            a = seg_alpha(local, t0, t1, dur)
            rot = spin * (local - t0) * 4.5 if spin else 0.0
            draw_hero(canvas, self.assets.get(fn, md), 1240, 535, 920, 640, alpha=a,
                      progress=(local - t0) / 0.85, fx=fx, circle_mask=(fx == "iris"),
                      zoom=1.0 + 0.04 * ease((local - t0) / 3.5), rot_deg=rot)

        self.draw_beat(canvas, sc, 0, local, dur, cx=410, cy=480, max_w=540, size=31, mode="phrase_cascade")
        self.draw_beat(canvas, sc, 1, local, dur, cx=410, cy=540, max_w=540, size=30, mode="char_glide")

    # ── SC07: Newton ──
    def sc_SC07_newton(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 7, sc["title"], local, dur)
        a_ship = seg_alpha(local, 0.0, 5.6, dur)
        a_blaeu = seg_alpha(local, 5.2, 11.0, dur)
        a_sky = seg_alpha(local, 10.6, 16.6, dur)
        a_princ = seg_alpha(local, 16.2, dur, dur)

        draw_hero(canvas, self.assets.get("ship.jpg", "natural"), 1280, 520, 860, 620,
                  alpha=a_ship, progress=local / 0.85, fx="tilt_rise", zoom=1.04)
        draw_hero(canvas, self.assets.get("blaeu_world_1664.jpg", "warm_plate"), 1280, 520, 900, 640,
                  alpha=a_blaeu, progress=(local - 5.2) / 0.85, fx="curtain_v", zoom=1.06, pan_x=(local - 5.2) * -10.0)
        draw_hero(canvas, self.assets.get("cellarius_macrocosmica.jpg", "natural"), 580, 535, 760, 640,
                  alpha=a_sky, progress=(local - 10.6) / 0.9, fx="iris", circle_mask=True)
        if a_sky > 0.05:
            ang = local * 1.3
            canvas.drawOval(skia.Rect.MakeXYWH(580 - 205, 535 - 120, 410, 240),
                            skia.Paint(Color=skcol(GOLD, 0.45 * a_sky), Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True))
            canvas.drawCircle(580 + 205 * math.cos(ang), 535 + 120 * math.sin(ang), 7.0,
                              skia.Paint(Color=skcol(ACCENT, a_sky), AntiAlias=True))
        draw_hero(canvas, self.assets.get("newton_principia.jpg", "etching_dark"), 580, 535, 580, 720,
                  alpha=a_princ, progress=(local - 16.2) / 0.9, fx="blur_develop", is_etching=True)

        self.draw_beat(canvas, sc, 0, local, dur, cx=450, cy=520, max_w=640, size=31, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1390, cy=520, max_w=640, size=32, mode="phrase_cascade")

    # ── SC08: Instrumentos — Hooke INTEIRO sem circle_mask para se ver bem o microscópio e as células! ──
    def sc_SC08_instrumentos(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 8, sc["title"], local, dur)
        a1 = seg_alpha(local, 0.0, 9.2, dur)
        a2 = seg_alpha(local, 8.8, 14.8, dur)
        a3 = seg_alpha(local, 14.4, dur, dur)

        draw_hero(canvas, self.assets.get("herschel_telescope_1789.jpg", "natural"),
                  580, 535, 760, 720, alpha=a1, progress=local / 0.95, fx="iris", circle_mask=True)
        # Díptico completo de Micrographia (células de cortiça à esquerda + microscópio completo à direita!)
        draw_hero(canvas, self.assets.get("hooke_micrographia.jpg", "etching_dark"),
                  1340, 535, 880, 560, alpha=a2, progress=(local - 8.8) / 0.9, fx="curtain_v",
                  circle_mask=False, is_etching=True)
        draw_hero(canvas, self.assets.get("merian_1705.jpg", "warm_plate"),
                  1340, 540, 620, 740, alpha=a3, progress=(local - 14.4) / 0.9, fx="slats", zoom=1.04)

        self.draw_beat(canvas, sc, 0, local, dur, cx=1390, cy=510, max_w=640, size=32, mode="line_curtain")
        self.draw_beat(canvas, sc, 1, local, dur, cx=460, cy=530, max_w=640, size=32, mode="char_glide")

    # ── SC09: O tempo ──
    def sc_SC09_tempo(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 9, sc["title"], local, dur)
        a1 = seg_alpha(local, 0.0, 9.0, dur)
        a2 = seg_alpha(local, 8.6, 14.0, dur)
        a3 = seg_alpha(local, 13.6, dur, dur)

        draw_hero(canvas, self.assets.get("harrison_chronometer.jpg", "natural"),
                  580, 535, 620, 720, alpha=a1, progress=local / 0.9, fx="iris", circle_mask=True)
        draw_hero(canvas, self.assets.get("stockholm_bracket_clock_1760s.jpg", "natural"),
                  1340, 540, 560, 740, alpha=a2, progress=(local - 8.6) / 0.9, fx="curtain_h")
        draw_hero(canvas, self.assets.get("gros_horloge_rouen.jpg", "natural"),
                  1340, 540, 600, 760, alpha=a3, progress=(local - 13.6) / 0.9, fx="tilt_rise")

        theta = 0.28 * math.sin(local * math.pi * 2.0)
        ox, oy = 960.0, 250.0
        ca = min(ease(local / 0.6), ease((dur - local) / 0.6))
        canvas.drawCircle(ox, oy, 50, skia.Paint(Color=skcol(GOLD, 0.28 * ca), Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))
        bx, by = ox + 42 * math.sin(theta), oy + 42 * math.cos(theta)
        draw_rule(canvas, ox, oy - 20, bx, by, GOLD, width=2.2, alpha=0.82 * ca)
        canvas.drawCircle(bx, by, 5.5, skia.Paint(Color=skcol(ACCENT, 0.9 * ca), AntiAlias=True))

        self.draw_beat(canvas, sc, 0, local, dur, cx=1390, cy=510, max_w=640, size=33, mode="blur_reveal")
        self.draw_beat(canvas, sc, 1, local, dur, cx=460, cy=520, max_w=640, size=33, mode="char_glide")

    # ── SC10: Trabalho ──
    def sc_SC10_trabalho(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 10, sc["title"], local, dur)
        seq = [
            ("spinning_jenny.jpg", "natural", 0.0, 5.2, 580, 535, 800, 600, "tilt_rise"),
            ("jethro_tull_seed_drill_1762.png", "warm_plate", 4.8, 10.0, 580, 540, 560, 720, "slats"),
            ("diderot_watermill.jpg", "warm_plate", 9.6, 16.0, 1340, 540, 600, 740, "curtain_v"),
            ("soho_manufactory.jpg", "natural", 15.6, dur, 960, 420, 1040, 520, "blur_develop"),
        ]
        for fn, md, t0, t1, cx, cy, mw, mh, fx in seq:
            a = seg_alpha(local, t0, t1, dur)
            draw_hero(canvas, self.assets.get(fn, md), cx, cy, mw, mh, alpha=a,
                      progress=(local - t0) / 0.85, fx=fx, zoom=1.0 + 0.04 * ease((local - t0) / 4.5))

        self.draw_beat(canvas, sc, 0, local, dur, cx=1390, cy=510, max_w=640, size=31, mode="phrase_cascade")
        if local < 15.6:
            self.draw_beat(canvas, sc, 1, local, dur, cx=460, cy=520, max_w=640, size=30, mode="char_glide")
        else:
            self.draw_beat(canvas, sc, 1, local, dur, cx=960, cy=820, max_w=1260, size=29, mode="char_glide")

    # ── SC11: Autómatos -> Anatomistas -> La Mettrie (separado faseadamente!) -> Paley ──
    def sc_SC11_homem_maquina(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 11, sc["title"], local, dur)
        a1a = seg_alpha(local, 0.0, 4.6, dur)
        a1b = seg_alpha(local, 4.2, 8.8, dur)
        a2a = seg_alpha(local, 8.6, 15.4, dur)
        a2b = seg_alpha(local, 15.0, 21.4, dur)
        a3 = seg_alpha(local, 21.0, dur, dur)

        draw_hero(canvas, self.assets.get("jaquetdroz_writer.jpg", "natural"),
                  1340, 535, 600, 720, alpha=a1a, progress=local / 0.85, fx="curtain_v")
        draw_hero(canvas, self.assets.get("jaquetdroz_writer_interior.jpg", "natural"),
                  1340, 535, 580, 740, alpha=a1b, progress=(local - 4.2) / 0.85, fx="tilt_rise", zoom=1.05)
        draw_hero(canvas, self.assets.get("albinus_anatomy.jpg", "warm_plate"),
                  560, 540, 580, 740, alpha=a2a, progress=(local - 8.6) / 0.85, fx="curtain_h")
        draw_hero(canvas, self.assets.get("lamettrie.jpg", "warm_plate"),
                  560, 540, 580, 720, alpha=a2b, progress=(local - 15.0) / 0.85, fx="blur_develop")
        draw_hero(canvas, self.assets.get("paley.jpg", "natural"),
                  1360, 540, 560, 700, alpha=a3, progress=(local - 21.0) / 0.9, fx="iris", circle_mask=True)

        self.draw_beat(canvas, sc, 0, local, dur, cx=450, cy=510, max_w=640, size=31, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1390, cy=515, max_w=660, size=30, mode="phrase_cascade")
        self.draw_beat(canvas, sc, 2, local, dur, cx=1390, cy=515, max_w=660, size=32, mode="char_glide", color=GOLD)
        self.draw_beat(canvas, sc, 3, local, dur, cx=480, cy=515, max_w=680, size=30, mode="line_curtain")

    # ── SC12: O Vapor ──
    def sc_SC12_vapor(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 12, sc["title"], local, dur)
        a1 = seg_alpha(local, 0.0, 5.4, dur)
        a2 = seg_alpha(local, 5.0, 9.4, dur)
        a3 = seg_alpha(local, 9.0, dur, dur)

        draw_hero(canvas, self.assets.get("denis_papin_1689.jpg", "natural"),
                  580, 540, 560, 720, alpha=a1, progress=local / 0.85, fx="curtain_h")
        draw_hero(canvas, self.assets.get("newcomen_beighton_1717.jpg", "warm_plate"),
                  580, 540, 580, 740, alpha=a2, progress=(local - 5.0) / 0.85, fx="slats")
        draw_hero(canvas, self.assets.get("watt_painting.jpg", "natural"),
                  1310, 530, 920, 660, alpha=a3, progress=(local - 9.0) / 0.9, fx="tilt_rise",
                  zoom=1.0 + 0.04 * ease((local - 9.0) / 9.0))
        draw_sig(canvas, self.assets.get("sig_watt.png", "sig_light"), 310, 760, 260, 88,
                 progress=(local - 10.0) / 2.2, alpha=a3)

        self.draw_beat(canvas, sc, 0, local, dur, cx=1390, cy=515, max_w=640, size=33, mode="blur_reveal")
        self.draw_beat(canvas, sc, 1, local, dur, cx=440, cy=480, max_w=640, size=31, mode="char_glide")

    # ── SC13: Lazare Carnot — Desgaste + Engrenagens que param às 23.2s ──
    def sc_SC13_lazare(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 13, sc["title"], local, dur)
        a1a = seg_alpha(local, 0.0, 5.4, dur)
        a1b = seg_alpha(local, 5.0, 10.2, dur)
        a_mech = seg_alpha(local, 10.0, 18.8, dur)
        a_gears = seg_alpha(local, 18.6, dur, dur)

        draw_hero(canvas, self.assets.get("lazare_carnot.jpg", "natural"),
                  1340, 535, 560, 720, alpha=a1a, progress=local / 0.85, fx="tilt_rise")
        draw_hero(canvas, self.assets.get("lcarnot_1803_title.png", "etching_dark"),
                  1340, 535, 560, 740, alpha=a1b, progress=(local - 5.0) / 0.85, fx="curtain_v", is_etching=True)
        draw_sig(canvas, self.assets.get("sig_lazare.png", "sig_light"), 310, 760, 260, 88,
                 progress=local / 2.4, alpha=min(a1a + a1b, 1.0))

        if a_mech > 0.01:
            if local < 14.8:
                ap = seg_alpha(local, 10.2, 14.8, dur, fi=0.5, fo=0.5)
                draw_hero(canvas, self.assets.get("lcarnot_1803_p255_choc.png", "etching_dark"),
                          580, 400, 760, 280, alpha=ap, highlight=(0.04, 0.32, 0.96, 0.68), hi_alpha=ap, is_etching=True)

            u_m = clamp01((local - 10.0) / 8.5)
            damp = math.exp(-u_m * 1.8)
            rail_y = 690.0
            sx_mid = 580.0
            stroke_x = sx_mid + math.sin(u_m * math.pi * 6.0) * 195.0 * damp
            draw_rule(canvas, 310, rail_y, 850, rail_y, MUTED, 3.0, 0.65 * a_mech)
            wear_len = 200.0 * ease(u_m * 1.1)
            draw_rule(canvas, sx_mid - wear_len, rail_y, sx_mid + wear_len, rail_y, ACCENT, 4.5, (0.35 + 0.50 * u_m) * a_mech)
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(stroke_x - 42, rail_y - 46, 84, 44), 6, 6),
                             skia.Paint(Color=skcol(GOLD, 0.85 * a_mech), AntiAlias=True))
            vel_m = abs(math.cos(u_m * math.pi * 6.0)) * damp
            if vel_m > 0.15:
                for si in range(5):
                    sa = (si * 1.7 + local * 9.0) % 1.0
                    spx = stroke_x - math.copysign(1.0, math.cos(u_m * math.pi * 6.0)) * (25 + sa * 55)
                    spy = rail_y - 4 - sa * 36 * (1.0 - sa * 0.4)
                    canvas.drawCircle(spx, spy, 2.8 * (1.0 - sa),
                                      skia.Paint(Color=skcol(ACCENT, vel_m * (1.0 - sa) * a_mech), AntiAlias=True))
            self.tb.draw_line(canvas, f"ATRITO E DESGASTE · RENDIMENTO {int(round(100 * damp))}%",
                              sx_mid, rail_y + 44, "body", 15, GOLD, alpha=a_mech, align="center", tracking=1.6)

        if a_gears > 0.01:
            t_g0, stop_dur = 18.6, 4.6  # param às 23.2s
            u_g = clamp01((local - t_g0) / stop_dur)
            p_exp = 2.4
            ang1 = 12.0 * (1.0 - (1.0 - u_g) ** (p_exp + 1.0)) / (p_exp + 1.0)
            vel_ratio = (1.0 - u_g) ** p_exp
            g_col = (int(GOLD[0] * vel_ratio + MUTED[0] * (1.0 - vel_ratio)),
                     int(GOLD[1] * vel_ratio + MUTED[1] * (1.0 - vel_ratio)),
                     int(GOLD[2] * vel_ratio + MUTED[2] * (1.0 - vel_ratio)))
            gy_base = 690.0
            gears = [
                (750.0, gy_base, 118.0, 96.0, 14, ang1, g_col),
                (962.0, gy_base - 48.0, 92.0, 74.0, 11, -ang1 * (14.0 / 11.0) + math.pi / 11.0, ACCENT if vel_ratio > 0.05 else MUTED),
                (1176.0, gy_base + 12.0, 134.0, 110.0, 16, ang1 * (14.0 / 16.0), COLD if vel_ratio < 0.1 else GOLD),
            ]
            for gcx, gcy, ro, rr, nt, ph, col in gears:
                gp = _gear_path(gcx, gcy, ro, rr, nt, ph)
                canvas.drawPath(gp, skia.Paint(Color=skcol(col, 0.18 * a_gears), AntiAlias=True))
                canvas.drawPath(gp, skia.Paint(Color=skcol(col, 0.86 * a_gears), Style=skia.Paint.kStroke_Style, StrokeWidth=2.2, AntiAlias=True))
                canvas.drawCircle(gcx, gcy, 16, skia.Paint(Color=skcol(col, 0.55 * a_gears), Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True))

        self.draw_beat(canvas, sc, 0, local, dur, cx=450, cy=510, max_w=680, size=30, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1390, cy=515, max_w=640, size=31, mode="phrase_cascade")
        self.draw_beat(canvas, sc, 2, local, dur, cx=960, cy=370, max_w=1120, size=34, mode="char_glide", color=IVORY)

    # ── SC14: Sadi Carnot — Clapeyron (1834/1837), seta W a sair do círculo, Quente T_H / Frio T_C ──
    def sc_SC14_sadi(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 14, sc["title"], local, dur)
        a1a = seg_alpha(local, 0.0, 7.2, dur)
        a1b = seg_alpha(local, 6.8, 13.8, dur)
        a2 = seg_alpha(local, 13.6, 22.8, dur)
        a3 = seg_alpha(local, 22.6, dur, dur)

        draw_hero(canvas, self.assets.get("sadi_carnot.jpg", "natural"),
                  560, 535, 560, 700, alpha=a1a, progress=local / 0.85, fx="tilt_rise")
        draw_hero(canvas, self.assets.get("carnot_1824_title.png", "etching_dark"),
                  560, 535, 560, 720, alpha=a1b, progress=(local - 6.8) / 0.85, fx="blur_develop", is_etching=True)
        draw_sig(canvas, self.assets.get("sig_sadi.png", "sig_light"), 1260, 760, 260, 85,
                 progress=local / 2.6, alpha=min(a1a + a1b, 1.0))

        draw_hero(canvas, self.assets.get("carnot_1824_p38_quote.png", "etching_dark"),
                  1340, 540, 840, 480, alpha=a2, progress=(local - 13.6) / 0.85, fx="slats",
                  highlight=(0.04, 0.25, 0.96, 0.78), hi_alpha=a2, is_etching=True)

        if a3 > 0.01:
            draw_hero(canvas, self.assets.get("clapeyron_1837_fig1.png", "warm_plate"),
                      1160, 535, 500, 520, alpha=a3, progress=(local - 22.6) / 0.85, fx="curtain_h")
            bx, by = 1600.0, 535.0
            # Caixa Quente T_H (índice H em maiúscula rebaixada)
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx - 115, by - 215, 230, 70), 8, 8),
                             skia.Paint(Color=skcol(ACCENT, 0.86 * a3), AntiAlias=True))
            self.tb.draw_sub_label(canvas, "Quente ", "T", "H", bx, by - 173, "body", 21, IVORY, alpha=a3)

            draw_rule(canvas, bx, by - 134, bx, by + 134, GOLD, width=3.5, alpha=a3)
            canvas.drawCircle(bx, by, 38, skia.Paint(Color=skcol(GOLD, 0.94 * a3), AntiAlias=True))
            self.tb.draw_line(canvas, "Ciclo", bx, by + 6, "body", 16, CHARCOAL_BG, alpha=a3, align="center")

            # Seta horizontal a sair do círculo para a direita representando saída de trabalho W!
            ax0, ax1 = bx + 42.0, bx + 158.0
            draw_rule(canvas, ax0, by, ax1, by, IVORY, width=3.2, alpha=a3)
            arr = skia.Path()
            arr.moveTo(ax1 + 8, by)
            arr.lineTo(ax1 - 7, by - 8)
            arr.lineTo(ax1 - 7, by + 8)
            arr.close()
            canvas.drawPath(arr, skia.Paint(Color=skcol(IVORY, a3), AntiAlias=True))
            self.tb.draw_line(canvas, "W", bx + 110, by - 16, "display", 26, IVORY, alpha=a3, align="center")

            # Caixa Frio T_C (índice C em maiúscula rebaixada)
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx - 115, by + 145, 230, 70), 8, 8),
                             skia.Paint(Color=skcol(COLD, 0.86 * a3), AntiAlias=True))
            self.tb.draw_sub_label(canvas, "Frio ", "T", "C", bx, by + 187, "body", 21, IVORY, alpha=a3)

        self.draw_beat(canvas, sc, 0, local, dur, cx=1360, cy=450, max_w=700, size=29, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=450, cy=520, max_w=640, size=32, mode="phrase_cascade")
        self.draw_beat(canvas, sc, 2, local, dur, cx=450, cy=510, max_w=640, size=30, mode="line_curtain")

    # ── SC15: Leis ──
    def sc_SC15_leis(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 15, sc["title"], local, dur)
        a1 = seg_alpha(local, 0.0, 9.8, dur)
        a2 = seg_alpha(local, 9.6, 21.2, dur)
        a3a = seg_alpha(local, 21.0, 28.6, dur)
        a3b = seg_alpha(local, 28.2, dur, dur)

        draw_hero(canvas, self.assets.get("joule_apparatus.png", "warm_plate"),
                  560, 535, 660, 660, alpha=a1, progress=local / 0.85, fx="curtain_v")
        draw_hero(canvas, self.assets.get("clausius_quote.png", "etching_dark"),
                  1320, 500, 820, 560, alpha=a2, progress=(local - 9.6) / 0.85, fx="blur_develop", is_etching=True)
        if a2 > 0.05:
            ar_x = 940.0 + 700.0 * ease((local - 10.0) / 3.5)
            draw_rule(canvas, 940, 835, ar_x, 835, ACCENT, width=3.2, alpha=a2)

        draw_hero(canvas, self.assets.get("thomson_1852_p304.png", "warm_plate"),
                  960, 385, 840, 420, alpha=a3a, progress=(local - 21.0) / 0.85, fx="curtain_h")
        draw_hero(canvas, self.assets.get("kelvin2.jpg", "natural"),
                  960, 385, 450, 450, alpha=a3b, progress=(local - 28.2) / 0.85, fx="iris",
                  crop=(0.12, 0.01, 0.90, 0.56), circle_mask=True)

        self.draw_beat(canvas, sc, 0, local, dur, cx=1390, cy=515, max_w=640, size=31, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=450, cy=515, max_w=640, size=30, mode="phrase_cascade")
        self.draw_beat(canvas, sc, 2, local, dur, cx=960, cy=815, max_w=1340, size=27, mode="char_glide")

    # ── SC16: Boltzmann — 240 discos em path batched (zero drop frames!) ──
    def sc_SC16_boltzmann(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 16, sc["title"], local, dur)
        a_sim = seg_alpha(local, 0.0, 12.0, dur)
        a_doc = seg_alpha(local, 11.8, dur, dur)

        if a_sim > 0.01:
            fps = self.gas["fps"]
            f_idx = min(len(self.gas["pos"]) - 1, max(0, int(local * fps)))
            pos, spd = self.gas["pos"][f_idx], self.gas["spd"][f_idx]
            bx, by, bw, bh = 140.0, 260.0, 720.0, 560.0
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by, bw, bh), 10, 10),
                             skia.Paint(Color=skcol((14, 19, 28), 0.72 * a_sim), AntiAlias=True))
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by, bw, bh), 10, 10),
                             skia.Paint(Color=skcol(GOLD, 0.34 * a_sim), Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))

            wopen = self.gas["wall_open_t"]
            if local < wopen + 0.7:
                op = ease((local - wopen) / 0.7)
                draw_rule(canvas, bx + bw * 0.5, by, bx + bw * 0.5, by + bh * 0.5 * (1.0 - op), GOLD, 2.5, (1.0 - op) * a_sim)
                draw_rule(canvas, bx + bw * 0.5, by + bh * (0.5 + 0.5 * op), bx + bw * 0.5, by + bh, GOLD, 2.5, (1.0 - op) * a_sim)

            # 6 bins de temperatura em Skia Path para 60 fps fluidos
            n_bins = 6
            paths = [skia.Path() for _ in range(n_bins)]
            for i in range(len(pos)):
                px, py = bx + float(pos[i, 0]) * bw, by + float(pos[i, 1]) * bh
                vn = clamp01((float(spd[i]) - 0.10) / 0.72)
                b = min(n_bins - 1, int(vn * n_bins))
                paths[b].addCircle(px, py, 4.3)
            for b, bp in enumerate(paths):
                vn = (b + 0.5) / n_bins
                col = (int(COLD[0] + (ACCENT[0] - COLD[0]) * vn), int(COLD[1] + (ACCENT[1] - COLD[1]) * vn), int(COLD[2] + (ACCENT[2] - COLD[2]) * vn))
                canvas.drawPath(bp, skia.Paint(Color=skcol(col, 0.94 * a_sim), AntiAlias=True))

            gx, gy, gw, gh = 1040.0, 510.0, 740.0, 310.0
            self.tb.draw_line(canvas, "S(t) = k log W(t)", 1410, 465, "display", 30, IVORY, alpha=a_sim, align="center")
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
            draw_hero(canvas, self.assets.get("boltzmann4.jpg", "natural"),
                      420, 540, 520, 680, alpha=a_doc, progress=(local - 11.8) / 0.85, fx="tilt_rise")
            draw_hero(canvas, self.assets.get("boltzmann_1896_p115_wahrscheinlichkeit.png", "etching_dark"),
                      1310, 770, 840, 240, alpha=a_doc, progress=(local - 12.2) / 0.85, fx="curtain_v",
                      highlight=(0.0, 0.44, 1.0, 0.92), hi_alpha=a_doc, is_etching=True)
            self.tb.draw_line(canvas, "S = k log W", 1310, 525, "display", 70, IVORY, alpha=a_doc, align="center")
            self.tb.draw_line(canvas, "NOTAÇÃO CONSAGRADA POR PLANCK", 1310, 570, "body", 15, GOLD, alpha=a_doc, align="center", tracking=2.0)

        self.draw_beat(canvas, sc, 0, local, dur, cx=1410, cy=300, max_w=720, size=30, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1310, cy=300, max_w=820, size=30, mode="phrase_cascade")

    # ── SC17: Séc XX ──
    def sc_SC17_sec20(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 17, sc["title"], local, dur)
        a1 = seg_alpha(local, 0.0, 7.8, dur)
        a2 = seg_alpha(local, 7.4, 15.2, dur)
        a3 = seg_alpha(local, 14.8, dur, dur)

        draw_hero(canvas, self.assets.get("solvay_1927.jpg", "natural"),
                  580, 535, 820, 620, alpha=a1, progress=local / 0.85, fx="slats")
        draw_hero(canvas, self.assets.get("eniac.jpg", "natural"),
                  580, 535, 840, 620, alpha=a2, progress=(local - 7.4) / 0.85, fx="curtain_v")
        draw_hero(canvas, self.assets.get("transistor_1947.jpg", "natural"),
                  580, 540, 720, 700, alpha=a3, progress=(local - 14.8) / 0.85, fx="iris", circle_mask=True, zoom=1.05)

        self.draw_beat(canvas, sc, 0, local, dur, cx=1410, cy=515, max_w=640, size=30, mode="line_curtain")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1410, cy=515, max_w=660, size=30, mode="char_glide")

    # ── SC18: Informação — ARPANET GEOGRAPHIC MAP (legível!) ──
    def sc_SC18_informacao(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 18, sc["title"], local, dur)
        a1 = seg_alpha(local, 0.0, 14.4, dur)
        a2a = seg_alpha(local, 14.2, 19.4, dur)
        a2b = seg_alpha(local, 19.0, 24.0, dur)
        a3 = seg_alpha(local, 23.6, dur, dur)

        draw_hero(canvas, self.assets.get("shannon_portrait.jpg", "natural"),
                  1180, 535, 340, 500, alpha=a1, progress=local / 0.8, fx="tilt_rise")
        draw_hero(canvas, self.assets.get("turing_1928.jpg", "natural"),
                  1560, 535, 340, 500, alpha=a1, progress=(local - 0.5) / 0.8, fx="tilt_rise")
        draw_hero(canvas, self.assets.get("telstar_1.jpg", "natural"),
                  580, 535, 640, 640, alpha=a2a, progress=(local - 14.2) / 0.85, fx="iris", circle_mask=True)
        # Mapa geográfico da ARPANET em tinta clara luminosa sobre o índigo!
        draw_hero(canvas, self.assets.get("arpanet_geo_1977.png", "etching_dark"),
                  580, 535, 880, 600, alpha=a2b, progress=(local - 19.0) / 0.85, fx="curtain_v",
                  circle_mask=False, is_etching=True)
        draw_hero(canvas, self.assets.get("skia_v8_landauer.png", "natural"),
                  1320, 535, 880, 620, alpha=a3, progress=(local - 23.6) / 0.85, fx="slats", zoom=1.03)

        self.draw_beat(canvas, sc, 0, local, dur, cx=480, cy=515, max_w=680, size=29, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=1410, cy=520, max_w=640, size=33, mode="blur_reveal")
        self.draw_beat(canvas, sc, 2, local, dur, cx=460, cy=520, max_w=640, size=32, mode="phrase_cascade")

    # ── SC19: Inteligência — "Séculos de ideias correm em instantes." + Clock de CPU onda quadrangular ──
    def sc_SC19_inteligencia(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 19, sc["title"], local, dur)
        a_lat = seg_alpha(local, 0.0, 14.0, dur)
        if a_lat > 0.01:
            cols_x = [1020.0, 1210.0, 1400.0, 1590.0]
            rows_y = [300.0, 440.0, 580.0, 720.0]
            for ci in range(3):
                for r1 in rows_y:
                    for r2 in rows_y:
                        pulse = 0.25 + 0.75 * max(0.0, math.sin(local * 2.2 - ci * 0.85 - r1 * 0.01))
                        col = ACCENT if ci == 2 and r2 == rows_y[1] else COLD
                        draw_rule(canvas, cols_x[ci], r1, cols_x[ci + 1], r2, col, width=1.6, alpha=0.40 * pulse * a_lat)
            for ci, x in enumerate(cols_x):
                for y in rows_y:
                    col = ACCENT if (ci == 3 and y == rows_y[1]) else (GOLD if ci == 0 else IVORY)
                    canvas.drawCircle(x, y, 7.0, skia.Paint(Color=skcol(col, 0.92 * a_lat), AntiAlias=True))

        # Onda quadrangular de clock CPU por baixo do texto de Beat 1 ("Séculos de ideias correm em instantes.")
        a_clk = seg_alpha(local, 8.4, 14.0, dur)
        if a_clk > 0.01:
            _draw_cpu_wave(canvas, 190.0, 620.0, 540.0, 26.0, local, 0.45, COLD, a_clk)
            self.tb.draw_line(canvas, "CLOCK CPU · FRACÇÕES DE INSTANTE", 460.0, 682.0, "body", 14, GOLD, alpha=0.85 * a_clk, align="center", tracking=2.0)

        a_jq = seg_alpha(local, 13.6, dur, dur)
        draw_hero(canvas, self.assets.get("jaquetdroz_writer.jpg", "natural"),
                  1360, 535, 620, 720, alpha=a_jq, progress=(local - 13.6) / 0.85, fx="blur_develop",
                  zoom=1.04, crop=(0.28, 0.0, 0.83, 0.68))

        self.draw_beat(canvas, sc, 0, local, dur, cx=460, cy=480, max_w=640, size=32, mode="char_glide")
        self.draw_beat(canvas, sc, 1, local, dur, cx=460, cy=475, max_w=640, size=35, mode="char_glide", color=IVORY)
        self.draw_beat(canvas, sc, 2, local, dur, cx=460, cy=515, max_w=680, size=30, mode="phrase_cascade")

    # ── SC20: Fecho em aberto ──
    def sc_SC20_fecho(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_top_title(canvas, 20, sc["title"], local, dur)
        a_im = seg_alpha(local, 0.0, 13.6, dur)
        draw_hero(canvas, self.assets.get("skia_v8_horizon.png", "natural"),
                  1340, 535, 780, 540, alpha=a_im, progress=local / 1.0, fx="curtain_h")

        self.draw_beat(canvas, sc, 0, local, dur, cx=460, cy=510, max_w=660, size=29, mode="char_glide")
        for bi, md in ((1, "blur_reveal"), (2, "char_glide"), (3, "phrase_cascade")):
            self.draw_beat(canvas, sc, bi, local, dur, cx=960, cy=500, max_w=1080, size=37, mode=md, color=IVORY)

    # ── SC21: Outro — Autor primeiro, coração a bater à esquerda + clock/neurónio à direita + scroll lento em baixo ──
    def sc_SC21_outro(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        cx, cy = W * 0.5, 405.0
        a_all = min(ease(local / 0.8), ease((dur - local) / 1.4))

        # Ciclo exacto de 108 BPM / 2 = 0.9 Hz (T = 1.1111 s, idêntico ao lub-dub em audio_v8.py)
        cycle_s = 60.0 / 54.0
        ph = (local % cycle_s) / cycle_s
        # Curva dupla de batimento ("lub" em 0.05, "dub" em 0.28)
        beat_env = math.exp(-((ph - 0.06) / 0.055) ** 2) + 0.65 * math.exp(-((ph - 0.28) / 0.060) ** 2)

        # ESQUERDA: Coração esquemático a bater no ritmo
        hx, hy = 270.0, 415.0
        h_scale = 92.0 * (1.0 + 0.14 * beat_env)
        hp = _heart_path(hx, hy, h_scale)
        canvas.drawPath(_heart_path(hx, hy, h_scale * (1.12 + 0.20 * beat_env)),
                        skia.Paint(Color=skcol(ACCENT, 0.15 * beat_env * a_all), Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True))
        canvas.drawPath(hp, skia.Paint(Color=skcol(ACCENT, (0.20 + 0.25 * beat_env) * a_all), AntiAlias=True))
        canvas.drawPath(hp, skia.Paint(Color=skcol(ACCENT, (0.80 + 0.20 * beat_env) * a_all),
                                       Style=skia.Paint.kStroke_Style, StrokeWidth=2.6, AntiAlias=True))
        self.tb.draw_line(canvas, "PULSO HUMANO", hx, hy + 108, "body", 14, MUTED, alpha=0.80 * a_all, align="center", tracking=2.0)

        # DIREITA: Onda quadrangular de CPU + nó neuronal sincronizado no mesmo batimento
        rx, ry = 1650.0, 415.0
        _draw_cpu_wave(canvas, rx - 115, ry, 230.0, 28.0, local, cycle_s * 0.5, COLD, a_all)
        # Disparo sináptico no ritmo exato do coração
        canvas.drawCircle(rx, ry - 66, 9.0 + 6.0 * beat_env, skia.Paint(Color=skcol(GOLD, (0.35 + 0.65 * beat_env) * a_all), AntiAlias=True))
        canvas.drawCircle(rx, ry - 66, 22.0 * (1.0 + 0.3 * beat_env),
                        skia.Paint(Color=skcol(COLD, 0.35 * beat_env * a_all), Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True))
        self.tb.draw_line(canvas, "CLOCK & SINAPSE", rx, ry + 108, "body", 14, MUTED, alpha=0.80 * a_all, align="center", tracking=2.0)

        # CENTRO: Autor na 1.ª linha + Tecnologias na 2.ª + Inércia + Greetz
        a1 = min(ease((local - 0.25) / 0.75), ease((dur - local - 0.8) / 1.0))
        a2 = min(ease((local - 1.1) / 0.75), ease((dur - local - 0.6) / 1.0))
        self.tb.draw_line(canvas, "Textos, direção e revisão: pmpfe", cx, 215, "display", 32, IVORY, alpha=a1, align="center")
        self.tb.draw_line(canvas, "aiGenerated demo (antigravity + gemini H, deepseek, Hy4 + Skia)",
                          cx, 272, "body", 22, BODY_INK, alpha=a1, align="center")
        self.tb.draw_line(canvas, "Inércia 2026", cx, 368, "display", 38, GOLD, alpha=a1, align="center")
        for gi, gln in enumerate(("Greetz cAmArAdAs", "icid", "saruga", "jeenio")):
            self.tb.draw_line(canvas, gln, cx, 442 + gi * 40, "display", 24, MUTED, alpha=a2, align="center")

        # FUNDO EM SCROLL LENTO: Referências e obras apresentadas (y = 700..1045)
        box_top, box_bot = 695.0, 1045.0
        draw_rule(canvas, 280, box_top - 12, W - 280, box_top - 12, GOLD, width=1.0, alpha=0.25 * a_all)
        canvas.save()
        canvas.clipRect(skia.Rect.MakeXYWH(120, box_top, W - 240, box_bot - box_top))
        line_gap = 36.0
        # Começa logo visível no terço inferior e sobe suavemente ao longo dos 16s
        scroll_y = (box_bot - 24.0) - clamp01(local / (dur - 0.4)) * (len(OUTRO_REFS) * line_gap + 260.0)
        for ri, rline in enumerate(OUTRO_REFS):
            if not rline:
                continue
            ry_line = scroll_y + ri * line_gap
            if ry_line < box_top - 30 or ry_line > box_bot + 30:
                continue
            # Esbatimento elegante no topo e no fundo da janela de scroll
            edge_a = clamp01((ry_line - box_top) / 48.0) * clamp01((box_bot - ry_line) / 48.0)
            is_hdr = rline.startswith("—")
            self.tb.draw_line(
                canvas, rline, cx, ry_line,
                "body_bold" if is_hdr else "body_light",
                17.0 if is_hdr else 17.5,
                GOLD if is_hdr else BODY_INK,
                alpha=(0.88 if is_hdr else 0.78) * edge_a * a_all,
                align="center",
            )
        canvas.restore()
