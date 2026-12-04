"""Cenas Skia GPU + SkSL para TermoLLM v8 — «Conquistar o tempo»."""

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

# Paleta escura arquival contínua (sem alternância brusca claro/escuro)
COSMOS_BG = (13, 16, 22)
CHARCOAL_BG = (21, 20, 18)
SLATE_BG = (16, 19, 26)
IVORY = (242, 237, 228)
BODY_INK = (227, 221, 210)
MUTED = (167, 159, 147)
ACCENT = (224, 90, 54)
GOLD = (205, 164, 95)
COLD = (118, 168, 212)


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease(x: float) -> float:
    t = clamp01(x)
    return t * t * (3.0 - 2.0 * t)


def beat_alpha(local: float, t0: float, t1: float, dur: float,
               fade_in: float = 0.42, fade_out: float = 0.38) -> float:
    """Alpha suave sem sobreposição fantasma entre compassos sequenciais."""
    a_in = ease((local - t0) / max(0.05, fade_in))
    if t1 >= dur - 0.15:
        a_out = ease((dur - local) / 0.42)
    else:
        a_out = ease((t1 - local) / max(0.05, fade_out))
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
        key = (text, kind, round(size, 1), round(max_width, 1), round(tracking, 2))
        if key in self._wrap_cache:
            return self._wrap_cache[key]
        out: list[str] = []
        for para in text.split("\n"):
            if not para.strip():
                out.append("")
                continue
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
            sp = skia.Paint(Color=skcol((0, 0, 0), 0.55 * alpha), AntiAlias=True)
            self._emit(canvas, text, x0 + 1.0, y + 2.0, f, sp, tracking)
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
                   line_height: float = 1.32, tracking: float = 0.0,
                   shadow: bool = True) -> float:
        lines = self.wrap(text, kind, size, max_width, tracking)
        step = size * line_height
        for i, ln in enumerate(lines):
            self.draw_line(canvas, ln, x, y + i * step, kind, size, color,
                           alpha=alpha, align=align, tracking=tracking, shadow=shadow)
        return len(lines) * step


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
        """mode: 'natural' | 'warm_plate' | 'sig_light'."""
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
            g = np.asarray(ImageOps.grayscale(im.convert("RGB")), dtype=np.float32)
            alpha_mask = np.clip((228.0 - g) * (255.0 / 160.0), 0.0, 255.0).astype(np.uint8)
            rgba = np.zeros((g.shape[0], g.shape[1], 4), dtype=np.uint8)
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


def draw_plate(canvas: skia.Canvas, img: skia.Image,
               cx: float, cy: float, max_w: float, max_h: float,
               alpha: float = 1.0, zoom: float = 1.0,
               crop: tuple[float, float, float, float] | None = None,
               border_col: tuple[int, int, int] = GOLD,
               highlight: tuple[float, float, float, float] | None = None,
               hi_alpha: float = 0.0) -> tuple[float, float, float, float]:
    """Desenha imagem com proporção exacta 1:1 e moldura fina museológica."""
    if alpha <= 0.005:
        return (cx, cy, 0.0, 0.0)
    iw, ih = float(img.width()), float(img.height())
    sx0, sy0, sw, sh = (0.0, 0.0, iw, ih) if crop is None else (
        crop[0] * iw, crop[1] * ih, (crop[2] - crop[0]) * iw, (crop[3] - crop[1]) * ih
    )
    scale = min(max_w / sw, max_h / sh)
    dw, dh = sw * scale, sh * scale
    x0, y0 = cx - dw * 0.5, cy - dh * 0.5
    rect = skia.Rect.MakeXYWH(x0, y0, dw, dh)

    if alpha > 0.05:
        sp = skia.Paint(Color=skcol((0, 0, 0), 0.34 * alpha), AntiAlias=True)
        canvas.drawRect(skia.Rect.MakeXYWH(x0 + 6, y0 + 10, dw, dh), sp)

    # Zoom suave centrado mantendo 1:1 dentro do clip da chapa
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    canvas.save()
    canvas.clipRect(rect)
    zw = dw * zoom
    zh = dh * zoom
    zrect = skia.Rect.MakeXYWH(cx - zw * 0.5, cy - zh * 0.5, zw, zh)
    canvas.drawImageRect(img, skia.Rect.MakeXYWH(sx0, sy0, sw, sh), zrect, samp,
                         skia.Paint(Alphaf=alpha))
    canvas.restore()

    if highlight is not None and hi_alpha > 0.01:
        hx0, hy0, hx1, hy1 = highlight
        hrect = skia.Rect.MakeXYWH(x0 + hx0 * dw, y0 + hy0 * dh,
                                   (hx1 - hx0) * dw, (hy1 - hy0) * dh)
        outer = skia.Path()
        outer.addRect(rect)
        outer.addRect(hrect)
        outer.setFillType(skia.PathFillType.kEvenOdd)
        canvas.drawPath(outer, skia.Paint(Color=skcol((14, 14, 14), 0.44 * hi_alpha * alpha)))
        draw_rule(canvas, hrect.left() - 8, hrect.top(), hrect.left() - 8, hrect.bottom(),
                  ACCENT, width=3.5, alpha=hi_alpha * alpha)

    bp = skia.Paint(Color=skcol(border_col, 0.32 * alpha),
                    Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True)
    canvas.drawRect(rect, bp)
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
                             [W, H, t, b[0]/255.0, b[1]/255.0, b[2]/255.0, 0.24, 0.015])
        elif bg_kind == "heat":
            draw_shader_rect(canvas, self.shaders["heat"], W, H, [W, H, t, 0.75])
        else:
            b = SLATE_BG
            draw_shader_rect(canvas, self.shaders["dark_plate"], W, H,
                             [W, H, t, b[0]/255.0, b[1]/255.0, b[2]/255.0, 0.26, 0.014])

    def draw_header(self, canvas: skia.Canvas, title: str, local: float, dur: float) -> None:
        if not title:
            return
        a = min(ease(local / 0.55), ease((dur - local) / 0.45))
        if a <= 0.005:
            return
        draw_rule(canvas, 96, 62, 96 + 48 * ease(local / 0.5), 62, ACCENT, width=3.5, alpha=a)
        self.tb.draw_line(canvas, title, 96, 114, "display", 42, IVORY, alpha=a)

    def draw_beats(self, canvas: skia.Canvas, beats: list[tuple[float, float, str]],
                   local: float, dur: float, x: float = 96.0, y: float = 200.0,
                   max_w: float = 700.0, size: float = 31.0, align: str = "left") -> None:
        """Desenha apenas os 1–2 blocos ativos com crossfade e leve movimento vertical."""
        for i, (t0, t1, txt) in enumerate(beats):
            a = beat_alpha(local, t0, t1, dur)
            if a <= 0.005:
                continue
            dy = (1.0 - ease((local - t0) / 0.6)) * 16.0
            has_dia = txt.lstrip().startswith("◇")
            # Se houver mais do que 1 bloco simultâneo, afasta suavemente
            cy = y + dy
            if has_dia:
                draw_diamond(canvas, x + 8, cy - 8, 7.0, ACCENT, alpha=a)
                self.tb.draw_block(canvas, txt.lstrip("◇ "), x + 28, cy, "sans_italic",
                                   size * 0.92, BODY_INK, max_w - 28, alpha=a,
                                   align=align, line_height=1.35)
            else:
                self.tb.draw_block(canvas, txt, x, cy, "sans", size, BODY_INK,
                                   max_w, alpha=a, align=align, line_height=1.38)

    def draw_footer(self, canvas: skia.Canvas, text: str, local: float, dur: float) -> None:
        if not text:
            return
        a = min(ease((local - 0.3) / 0.5), ease((dur - local) / 0.4))
        self.tb.draw_line(canvas, text, 96, 1044, "sans", 14, MUTED, alpha=0.65 * a)

    def render_scene(self, canvas: skia.Canvas, sc: dict, t: float) -> None:
        local = t - sc["start"]
        dur = sc["dur"]
        sid = sc["id"]
        fn = getattr(self, f"sc_{sid}", None)
        if fn is None:
            self.draw_bg(canvas, sc["bg"], t)
            self.draw_header(canvas, sc["title"], local, dur)
            if "beats" in sc:
                self.draw_beats(canvas, sc["beats"], local, dur)
        else:
            fn(canvas, sc, t, local, dur)
        self.draw_footer(canvas, sc.get("footer", ""), local, dur)

    # ── SC01: Intro só título à demoscene (sem subtítulo, sem imagens) ──
    def sc_SC01_intro(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.14)
        cx, cy = W * 0.5, H * 0.5 - 12.0
        a_fade = min(ease(local / 0.9), ease((dur - local) / 0.65))
        # Anéis concêntricos de astrolábio em convergência lenta (demoscene sóbria)
        conv = 1.0 + (1.0 - ease(local / 3.2)) * 0.25
        for idx, (rad, spd, col, deg) in enumerate((
            (370, 0.14, GOLD, 240),
            (280, -0.22, ACCENT, 195),
            (190, 0.34, COLD, 220),
        )):
            r = rad * conv
            ang = local * spd + idx * 1.15
            p = skia.Paint(Color=skcol(col, 0.28 * a_fade), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=1.8, AntiAlias=True)
            canvas.drawArc(skia.Rect.MakeXYWH(cx - r, cy - r, r * 2, r * 2),
                           math.degrees(ang), deg, False, p)
            px = cx + r * math.cos(ang)
            py = cy + r * math.sin(ang)
            canvas.drawCircle(px, py, 4.5, skia.Paint(Color=skcol(col, 0.72 * a_fade), AntiAlias=True))

        # Filete central + revelação progressiva palavra a palavra
        rule_w = 110.0 * ease((local - 0.4) / 0.8)
        draw_rule(canvas, cx - rule_w * 0.5, cy - 68, cx + rule_w * 0.5, cy - 68,
                  ACCENT, width=3.5, alpha=a_fade)

        words = [("Conquistar", 0.5), ("o", 1.3), ("tempo", 1.9)]
        sizes = 76.0
        gap = 20.0
        tot_w = sum(self.tb.measure(w, "display", sizes) for w, _ in words) + gap * (len(words) - 1)
        wx = cx - tot_w * 0.5
        for w, t0 in words:
            wa = min(ease((local - t0) / 0.65), ease((dur - local) / 0.65))
            wy = cy + 16 + (1.0 - ease((local - t0) / 0.7)) * 18.0
            self.tb.draw_line(canvas, w, wx, wy, "display", sizes, IVORY, alpha=wa)
            wx += self.tb.measure(w, "display", sizes) + gap

    # ── SC02: Início do tempo ──
    def sc_SC02_inicio(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        u = clamp01(local / dur)
        self.draw_bg(canvas, "cosmos", t, cool=0.10 + 0.75 * u)
        self.draw_header(canvas, sc["title"], local, dur)

        # Texto em posição progressiva: centro-esquerda (compasso 1) → baixo-esquerda (compasso 2)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=280, max_w=640, size=34)

        # Disco cósmico à direita com crossfade CMB -> Carina -> Blue Marble
        cx, cy, rad = 1320.0, 495.0, 345.0
        p1 = clamp01(1.0 - max(0.0, local - 3.0) / 1.4)
        p2 = clamp01((local - 3.0) / 1.4) * clamp01(1.0 - max(0.0, local - 6.8) / 1.4)
        p3 = clamp01((local - 6.8) / 1.4)
        layers = [("cmb.jpg", p1), ("carina_nebula.jpg", p2), ("earth.jpg", p3)]
        canvas.save()
        clip = skia.Path()
        clip.addCircle(cx, cy, rad)
        canvas.clipPath(clip, doAntiAlias=True)
        samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        for fname, a in layers:
            if a <= 0.01:
                continue
            im = self.assets.get(fname, "natural")
            zoom = 1.0 + 0.06 * u
            sc_i = max((rad * 2 * zoom) / im.width(), (rad * 2 * zoom) / im.height())
            dw, dh = im.width() * sc_i, im.height() * sc_i
            canvas.drawImageRect(im, skia.Rect.MakeWH(im.width(), im.height()),
                                 skia.Rect.MakeXYWH(cx - dw * 0.5, cy - dh * 0.5, dw, dh),
                                 samp, skia.Paint(Alphaf=a))
        canvas.restore()
        canvas.drawCircle(cx, cy, rad, skia.Paint(Color=skcol(GOLD, 0.35),
                                                 Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True))

        # Escala temporal logarítmica contínua
        age = 13.8 * ((1.0 - ease(u)) ** 2.2)
        lbl = f"{age:.1f} Ga" if age >= 0.15 else "presente"
        self.tb.draw_line(canvas, f"ESCALA CÓSMICA · {lbl.upper()}", cx, cy + rad + 52,
                          "sans", 16, GOLD, align="center", tracking=2.2)

    # ── SC03: Vida ──
    def sc_SC03_vida(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.55)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=280, max_w=640, size=34)

        # Beat 1: Haeckel Kunstformen (organismos) -> Beat 2: Árvore da Vida (Haeckel 1874) revelada da raiz à copa
        a1 = min(ease(local / 0.7), ease((6.6 - local) / 1.1))
        a2 = min(ease((local - 4.8) / 1.0), ease((dur - local) / 0.5))
        if a1 > 0.01:
            draw_plate(canvas, self.assets.get("haeckel_stephoidea.jpg", "natural"),
                       1110, 520, 480, 740, alpha=a1, zoom=1.0 + 0.05 * ease(local / 6.0))
        if a2 > 0.01:
            reveal = ease((local - 4.9) / 3.8)
            im = self.assets.get("haeckel_tree_1874.jpg", "warm_plate")
            # Revelar da raiz (base) para a copa usando clip vertical progressivo
            cx, cy, mw, mh = 1490.0, 520.0, 560.0, 780.0
            sc_f = min(mw / im.width(), mh / im.height())
            dw, dh = im.width() * sc_f, im.height() * sc_f
            y0 = cy - dh * 0.5
            canvas.save()
            canvas.clipRect(skia.Rect.MakeXYWH(cx - dw * 0.5 - 4, y0 + dh * (1.0 - reveal), dw + 8, dh * reveal + 4))
            draw_plate(canvas, im, cx, cy, mw, mh, alpha=a2)
            canvas.restore()

    # ── SC04..SC10 helper + cenas individuais ──
    def sc_SC04_natureza(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "heat", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=660, size=31)
        a1 = min(ease(local / 0.7), ease((dur - local) / 0.5))
        a2 = min(ease((local - 4.4) / 0.8), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("figuier_1870.png", "warm_plate"),
                   1120, 520, 470, 740, alpha=a1, zoom=1.0 + 0.04 * (local / dur))
        draw_plate(canvas, self.assets.get("biface_acheulean.jpg", "natural"),
                   1600, 520, 420, 460, alpha=a2, zoom=1.0 + 0.05 * ease((local - 4.4) / 6.0))

    def sc_SC05_escrita(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=630, size=32)
        slots = [
            ("lascaux_painting.jpg", "natural", 1070, 310, 440, 330, 0.2),
            ("plimpton_322.jpg", "natural", 1560, 310, 440, 330, 2.4),
            ("euclid_p_oxy_29.jpg", "warm_plate", 1070, 710, 440, 330, 5.2),
            ("antikythera_1.jpg", "natural", 1560, 710, 440, 330, 7.8),
        ]
        for fn, md, px, py, pw, ph, t0 in slots:
            a = min(ease((local - t0) / 0.7), ease((dur - local) / 0.5))
            draw_plate(canvas, self.assets.get(fn, md), px, py, pw, ph, alpha=a)
        # Sobreposição geométrica euclidiana discreta sobre P.Oxy
        if local > 5.8:
            ga = min(ease((local - 5.8) / 0.9), ease((dur - local) / 0.5)) * 0.55
            canvas.drawCircle(1070, 710, 82, skia.Paint(Color=skcol(ACCENT, ga),
                                                         Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True))

    def sc_SC06_arquitectura(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=270, max_w=620, size=30)
        # Sequência cronológica progressiva: 3 no topo → 2 grandes em baixo (incl. Mosteiro da Batalha)
        items = [
            ("stonehenge.jpg", "natural", 960, 295, 310, 270, 0.2),
            ("pont_du_gard.jpg", "natural", 1310, 295, 330, 270, 2.2),
            ("villard_perpetuum.jpg", "warm_plate", 1650, 295, 290, 270, 4.2),
            ("batalha_monastery.jpg", "natural", 1110, 700, 540, 370, 6.2),
            ("prague_clock.jpg", "natural", 1600, 700, 380, 370, 8.4),
        ]
        for fn, md, px, py, pw, ph, t0 in items:
            a = min(ease((local - t0) / 0.7), ease((dur - local) / 0.5))
            draw_plate(canvas, self.assets.get(fn, md), px, py, pw, ph, alpha=a)

    def sc_SC07_newton(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=270, max_w=630, size=31)
        p1 = min(ease(local / 0.7), ease((dur - local) / 0.5))
        p2 = min(ease((local - 4.8) / 0.8), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("ship.jpg", "natural"), 1070, 300, 430, 320, alpha=p1)
        draw_plate(canvas, self.assets.get("blaeu_world_1664.jpg", "natural"), 1550, 300, 450, 320, alpha=p1)
        draw_plate(canvas, self.assets.get("cellarius_macrocosmica.jpg", "natural"), 1070, 705, 430, 340, alpha=p2)
        draw_plate(canvas, self.assets.get("newton_principia.jpg", "warm_plate"), 1550, 705, 340, 340, alpha=p2)
        if p2 > 0.05:
            # Elipse kepleriana animada ligando Terra e céu
            cx, cy = 1070.0, 705.0
            ang = local * 1.4
            canvas.drawOval(skia.Rect.MakeXYWH(cx - 150, cy - 95, 300, 190),
                            skia.Paint(Color=skcol(GOLD, 0.45 * p2), Style=skia.Paint.kStroke_Style,
                                       StrokeWidth=1.8, AntiAlias=True))
            px, py = cx + 150 * math.cos(ang), cy + 95 * math.sin(ang)
            canvas.drawCircle(px, py, 6.0, skia.Paint(Color=skcol(ACCENT, p2), AntiAlias=True))

    def sc_SC08_instrumentos(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=630, size=31)
        a_tel = min(ease(local / 0.7), ease((dur - local) / 0.5))
        a_mic = min(ease((local - 4.8) / 0.8), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("herschel_telescope_1789.jpg", "natural"),
                   1110, 310, 430, 370, alpha=a_tel, zoom=1.0 + 0.04 * (local / dur))
        draw_plate(canvas, self.assets.get("hooke_micrographia.jpg", "warm_plate"),
                   1110, 720, 440, 310, alpha=a_mic)
        draw_plate(canvas, self.assets.get("merian_1705.jpg", "natural"),
                   1590, 520, 430, 730, alpha=a_mic)

    def sc_SC09_tempo(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=630, size=32)
        a1 = min(ease(local / 0.7), ease((dur - local) / 0.5))
        a2 = min(ease((local - 4.5) / 0.8), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("harrison_chronometer.jpg", "natural"),
                   1000, 505, 310, 680, alpha=a1)
        draw_plate(canvas, self.assets.get("stockholm_bracket_clock_1760s.jpg", "natural"),
                   1340, 505, 310, 680, alpha=a2)
        draw_plate(canvas, self.assets.get("gros_horloge_rouen.jpg", "natural"),
                   1680, 505, 310, 680, alpha=a2)
        # Batimento visual a 1 Hz (pêndulo/escape discreto)
        theta = 0.28 * math.sin(local * math.pi * 2.0)
        ox, oy = 410.0, 640.0
        canvas.drawCircle(ox, oy, 76, skia.Paint(Color=skcol(GOLD, 0.25 * a1),
                                                Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))
        bx = ox + 64 * math.sin(theta)
        by = oy + 64 * math.cos(theta)
        draw_rule(canvas, ox, oy - 30, bx, by, GOLD, width=2.5, alpha=0.8 * a1)
        canvas.drawCircle(bx, by, 7.0, skia.Paint(Color=skcol(ACCENT, 0.9 * a1), AntiAlias=True))

    def sc_SC10_trabalho(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=630, size=30)
        a1 = min(ease(local / 0.7), ease((dur - local) / 0.5))
        a2 = min(ease((local - 5.0) / 0.8), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("spinning_jenny.jpg", "natural"), 1070, 305, 430, 310, alpha=a1)
        draw_plate(canvas, self.assets.get("jethro_tull_seed_drill_1762.png", "warm_plate"), 1550, 305, 430, 310, alpha=a1)
        draw_plate(canvas, self.assets.get("diderot_watermill.jpg", "natural"), 1070, 710, 430, 340, alpha=a2)
        draw_plate(canvas, self.assets.get("soho_manufactory.jpg", "natural"), 1550, 710, 450, 340, alpha=a2)

    def sc_SC11_homem_maquina(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=630, size=30)
        # 3 compassos equilibrados (19 s total)
        a1 = min(ease(local / 0.6), ease((7.2 - local) / 0.8))
        a2 = min(ease((local - 5.4) / 0.7), ease((13.6 - local) / 0.8))
        a3 = min(ease((local - 11.8) / 0.7), ease((dur - local) / 0.5))

        if a1 > 0.01:
            draw_plate(canvas, self.assets.get("jaquetdroz_writer_interior.jpg", "natural"), 1000, 470, 290, 500, alpha=a1)
            draw_plate(canvas, self.assets.get("jaquetdroz_writer.jpg", "natural"), 1320, 470, 290, 500, alpha=a1)
            draw_plate(canvas, self.assets.get("vaucanson_duck2.jpg", "warm_plate"), 1650, 470, 310, 420, alpha=a1)
        if a2 > 0.01:
            draw_plate(canvas, self.assets.get("albinus_anatomy.jpg", "natural"), 1140, 515, 420, 680, alpha=a2)
            draw_plate(canvas, self.assets.get("lamettrie.jpg", "warm_plate"), 1590, 515, 390, 580, alpha=a2)
        if a3 > 0.01:
            draw_plate(canvas, self.assets.get("paley.jpg", "natural"), 1340, 515, 460, 680, alpha=a3, zoom=1.0 + 0.04 * ease((local - 12.0)/6.0))

    def sc_SC12_vapor(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "heat", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=640, size=31)
        a1 = min(ease(local / 0.7), ease((dur - local) / 0.5))
        a2 = min(ease((local - 4.8) / 0.8), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("denis_papin_1689.jpg", "natural"), 1070, 295, 400, 320, alpha=a1)
        draw_plate(canvas, self.assets.get("newcomen_beighton_1717.jpg", "warm_plate"), 1540, 295, 400, 320, alpha=a1)
        draw_plate(canvas, self.assets.get("watt_painting.jpg", "natural"), 1300, 710, 690, 350, alpha=a2)
        draw_sig(canvas, self.assets.get("sig_watt.png", "sig_light"), 96, 620, 280, 95,
                 progress=(local - 6.0) / 2.2, alpha=a2)

    def sc_SC13_lazare(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=260, max_w=640, size=29)

        a_ret = min(ease(local / 0.7), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("lazare_carnot.jpg", "natural"), 1090, 320, 360, 440, alpha=a_ret)
        draw_plate(canvas, self.assets.get("lcarnot_1803_title.png", "warm_plate"), 1520, 320, 360, 440, alpha=a_ret)
        draw_sig(canvas, self.assets.get("sig_lazare.png", "sig_light"), 96, 620, 280, 95,
                 progress=local / 2.4, alpha=min(ease(local/0.5), ease((9.5 - local)/0.7)))

        # p. 255 aparece SÓ brevemente (4.5..7.5s) ao lado das esferas a colidir, nunca sozinha!
        a_p255 = min(ease((local - 4.6) / 0.6), ease((7.8 - local) / 0.7))
        if a_p255 > 0.01:
            draw_plate(canvas, self.assets.get("lcarnot_1803_p255_choc.png", "warm_plate"),
                       1280, 720, 680, 260, alpha=a_p255, highlight=(0.05, 0.35, 0.95, 0.65), hi_alpha=a_p255)

        # Animação de colisão inelástica / atrito (peças abrandam até parar)
        a_col = min(ease((local - 4.8) / 0.6), ease((dur - local) / 0.6))
        if a_col > 0.01:
            cx_l, cx_r, cy = 1040.0, 1560.0, 880.0
            u = clamp01((local - 4.8) / 8.0)
            damp = math.exp(-u * 2.6)
            x1 = 1300.0 - abs(math.cos(u * math.pi * 3.5)) * 220.0 * damp
            x2 = 1300.0 + abs(math.cos(u * math.pi * 3.5)) * 220.0 * damp
            draw_rule(canvas, cx_l, cy, cx_r, cy, MUTED, width=1.5, alpha=0.45 * a_col)
            canvas.drawCircle(x1, cy, 18, skia.Paint(Color=skcol(GOLD, 0.9 * a_col), AntiAlias=True))
            canvas.drawCircle(x2, cy, 18, skia.Paint(Color=skcol(ACCENT, 0.9 * a_col), AntiAlias=True))

    def sc_SC14_sadi(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=260, max_w=640, size=29)

        a1 = min(ease(local / 0.7), ease((10.9 - local) / 0.6))
        a2 = min(ease((local - 5.2) / 0.6), ease((10.9 - local) / 0.6))
        a3 = min(ease((local - 10.8) / 0.6), ease((dur - local) / 0.5))

        if a1 > 0.01:
            draw_plate(canvas, self.assets.get("sadi_carnot.jpg", "natural"), 1100, 320, 370, 420, alpha=a1)
            draw_plate(canvas, self.assets.get("carnot_1824_title.png", "warm_plate"), 1530, 320, 370, 420, alpha=a1)
            draw_sig(canvas, self.assets.get("sig_sadi.png", "sig_light"), 96, 650, 260, 85,
                     progress=local / 2.4, alpha=a1)
        if a2 > 0.01:
            draw_plate(canvas, self.assets.get("carnot_1824_p38_quote.png", "warm_plate"),
                       1315, 730, 740, 270, alpha=a2, highlight=(0.04, 0.25, 0.96, 0.78), hi_alpha=a2)
        if a3 > 0.01:
            draw_plate(canvas, self.assets.get("clapeyron_1837_fig1.png", "warm_plate"),
                       1140, 520, 480, 520, alpha=a3)
            # Diagrama vectorial fluxo T_H -> W -> T_C
            bx, by = 1580.0, 520.0
            canvas.drawRect(skia.Rect.MakeXYWH(bx - 120, by - 220, 240, 76),
                            skia.Paint(Color=skcol(ACCENT, 0.85 * a3), AntiAlias=True))
            self.tb.draw_line(canvas, "QUENTE (T_H)", bx, by - 174, "sans", 20, IVORY, alpha=a3, align="center")
            draw_rule(canvas, bx, by - 134, bx, by + 134, GOLD, width=4.0, alpha=a3)
            canvas.drawCircle(bx, by, 42, skia.Paint(Color=skcol(GOLD, 0.9 * a3), AntiAlias=True))
            self.tb.draw_line(canvas, "W", bx, by + 10, "display", 28, CHARCOAL_BG, alpha=a3, align="center")
            canvas.drawRect(skia.Rect.MakeXYWH(bx - 120, by + 144, 240, 76),
                            skia.Paint(Color=skcol(COLD, 0.85 * a3), AntiAlias=True))
            self.tb.draw_line(canvas, "FRIO (T_C)", bx, by + 190, "sans", 20, IVORY, alpha=a3, align="center")

    def sc_SC15_leis(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "charcoal", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=260, max_w=640, size=29)

        a1 = min(ease(local / 0.7), ease((5.4 - local) / 0.6))
        a2 = min(ease((local - 5.0) / 0.6), ease((11.0 - local) / 0.6))
        a3 = min(ease((local - 10.9) / 0.6), ease((dur - local) / 0.5))

        if a1 > 0.01:
            draw_plate(canvas, self.assets.get("joule_apparatus.png", "warm_plate"), 1140, 500, 440, 520, alpha=a1)
            draw_plate(canvas, self.assets.get("joule_1843_p839_equivalent.png", "warm_plate"), 1580, 500, 380, 520, alpha=a1)
        if a2 > 0.01:
            draw_plate(canvas, self.assets.get("clausius.jpg", "natural"), 1100, 490, 360, 540, alpha=a2)
            draw_plate(canvas, self.assets.get("clausius_quote.png", "warm_plate"), 1550, 490, 460, 500, alpha=a2)
        if a3 > 0.01:
            draw_plate(canvas, self.assets.get("thomson_1852_p304.png", "warm_plate"), 1140, 500, 460, 540, alpha=a3)
            draw_plate(canvas, self.assets.get("kelvin2.jpg", "natural"), 1600, 500, 370, 540, alpha=a3)

    def sc_SC16_boltzmann(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=225, max_w=630, size=28)

        # Fase 1 (0..8.8s): Simulação Maxwell-Boltzmann 2D em tempo real + S(t) = k log W com flutuações
        a_sim = min(ease(local / 0.6), ease((8.9 - local) / 0.7))
        if a_sim > 0.01:
            fps = self.gas["fps"]
            f_idx = min(len(self.gas["pos"]) - 1, max(0, int(local * fps)))
            pos = self.gas["pos"][f_idx]
            spd = self.gas["spd"][f_idx]
            bx, by, bw, bh = 860.0, 210.0, 520.0, 440.0
            canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh), skia.Paint(Color=skcol((10, 13, 19), a_sim)))
            canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh),
                            skia.Paint(Color=skcol(IVORY, 0.35 * a_sim), Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))

            wopen = self.gas["wall_open_t"]
            if local < wopen + 0.6:
                op = ease((local - wopen) / 0.6)
                draw_rule(canvas, bx + bw * 0.5, by, bx + bw * 0.5, by + bh * 0.5 * (1.0 - op), GOLD, 2.5, (1.0 - op) * a_sim)
                draw_rule(canvas, bx + bw * 0.5, by + bh * (0.5 + 0.5 * op), bx + bw * 0.5, by + bh, GOLD, 2.5, (1.0 - op) * a_sim)

            for i in range(len(pos)):
                px = bx + float(pos[i, 0]) * bw
                py = by + float(pos[i, 1]) * bh
                vn = clamp01((float(spd[i]) - 0.10) / 0.72)
                col = (
                    int(COLD[0] + (ACCENT[0] - COLD[0]) * vn),
                    int(COLD[1] + (ACCENT[1] - COLD[1]) * vn),
                    int(COLD[2] + (ACCENT[2] - COLD[2]) * vn),
                )
                canvas.drawCircle(px, py, 6.2, skia.Paint(Color=skcol(col, 0.25 * a_sim), AntiAlias=True))
                canvas.drawCircle(px, py, 3.6, skia.Paint(Color=skcol(col, 0.96 * a_sim), AntiAlias=True))

            # Gráfico ao vivo S(t) = k log W(t)
            gx, gy, gw, gh = 1430.0, 260.0, 400.0, 320.0
            self.tb.draw_line(canvas, "S(t) = k log W(t)", gx, 224, "display", 26, IVORY, alpha=a_sim)
            draw_rule(canvas, gx, gy, gx, gy + gh, MUTED, 1.5, 0.5 * a_sim)
            draw_rule(canvas, gx, gy + gh, gx + gw, gy + gh, MUTED, 1.5, 0.5 * a_sim)
            lw = self.gas["logw"]
            s_min, s_max = float(np.min(lw)) - 2.0, float(np.max(lw)) + 4.0
            n_tot = len(lw)
            ep = skia.Path()
            for k in range(f_idx + 1):
                ex = gx + (k / max(1, n_tot - 1)) * gw
                ey = gy + gh - ((float(lw[k]) - s_min) / max(1.0, s_max - s_min)) * gh * 0.90
                ep.moveTo(ex, ey) if k == 0 else ep.lineTo(ex, ey)
            canvas.drawPath(ep, skia.Paint(Color=skcol(ACCENT, 0.95 * a_sim), Style=skia.Paint.kStroke_Style, StrokeWidth=2.8, AntiAlias=True))

        # Fase 2 (8.8..15.5s): Retrato + Gastheorie p. 115 + S = k log W (notação de Planck)
        a_doc = min(ease((local - 8.7) / 0.7), ease((dur - local) / 0.5))
        if a_doc > 0.01:
            draw_plate(canvas, self.assets.get("boltzmann4.jpg", "natural"), 1570, 410, 360, 460, alpha=a_doc)
            draw_plate(canvas, self.assets.get("boltzmann_1896_p115_wahrscheinlichkeit.png", "warm_plate"),
                       1140, 770, 760, 220, alpha=a_doc, highlight=(0.0, 0.44, 1.0, 0.92), hi_alpha=a_doc)
            self.tb.draw_line(canvas, "S = k log W", 96, 700, "display", 68, IVORY, alpha=a_doc)
            self.tb.draw_line(canvas, "NOTAÇÃO CONSAGRADA POR PLANCK", 98, 742, "sans", 15, GOLD, alpha=a_doc, tracking=2.0)

    def sc_SC17_sec20(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "slate", t)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=640, size=30)
        a1 = min(ease(local / 0.7), ease((dur - local) / 0.5))
        a2 = min(ease((local - 4.8) / 0.7), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("solvay_1927.jpg", "natural"), 1070, 305, 440, 320, alpha=a1)
        draw_plate(canvas, self.assets.get("eniac.jpg", "natural"), 1550, 305, 440, 320, alpha=a1)
        draw_plate(canvas, self.assets.get("transistor_1947.jpg", "natural"), 1310, 710, 460, 340, alpha=a2, zoom=1.0 + 0.06 * ease((local - 4.8)/6.0))

    def sc_SC18_informacao(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.80)
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=250, max_w=630, size=28)

        a1 = min(ease(local / 0.6), ease((dur - local) / 0.5))
        a2 = min(ease((local - 4.8) / 0.7), ease((dur - local) / 0.5))
        a3 = min(ease((local - 9.8) / 0.7), ease((dur - local) / 0.5))

        draw_plate(canvas, self.assets.get("shannon_portrait.jpg", "natural"), 1010, 290, 290, 320, alpha=a1)
        draw_plate(canvas, self.assets.get("turing_1928.jpg", "natural"), 1320, 290, 290, 320, alpha=a1)
        draw_plate(canvas, self.assets.get("telstar_1.jpg", "natural"), 1630, 290, 300, 320, alpha=a2)
        draw_plate(canvas, self.assets.get("arpanet_1977.png", "warm_plate"), 1070, 710, 440, 340, alpha=a2)
        if a3 > 0.01:
            draw_plate(canvas, self.assets.get("skia_v8_landauer.png", "natural"),
                       1560, 710, 480, 340, alpha=a3, zoom=1.0 + 0.04 * ease((local - 9.8)/5.0))

    def sc_SC19_inteligencia(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.85)
        draw_shader_rect(canvas, self.shaders["lattice"], W, H, [W, H, t, 0.55])
        self.draw_header(canvas, sc["title"], local, dur)
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=275, max_w=640, size=31)

        # Malha de atenção vectorial animada (sem legenda, conforme pedido!)
        a_lat = min(ease(local / 0.7), ease((dur - local) / 0.5))
        cols_x = [910.0, 1060.0, 1210.0, 1340.0]
        rows_y = [330.0, 450.0, 570.0, 690.0]
        for ci in range(len(cols_x) - 1):
            for r1 in rows_y:
                for r2 in rows_y:
                    pulse = 0.25 + 0.75 * max(0.0, math.sin(local * 2.2 - ci * 0.9 - r1 * 0.01))
                    col = ACCENT if ci == 2 and r2 == rows_y[1] else COLD
                    draw_rule(canvas, cols_x[ci], r1, cols_x[ci + 1], r2, col, width=1.4, alpha=0.35 * pulse * a_lat)
        for ci, x in enumerate(cols_x):
            for y in rows_y:
                col = ACCENT if (ci == 3 and y == rows_y[1]) else (GOLD if ci == 0 else IVORY)
                canvas.drawCircle(x, y, 6.0, skia.Paint(Color=skcol(col, 0.9 * a_lat), AntiAlias=True))

        # Escritor de Jaquet-Droz com CROP exato do utilizador (apenas o boneco, sem pedestal!)
        a_jq = min(ease((local - 4.6) / 0.8), ease((dur - local) / 0.5))
        draw_plate(canvas, self.assets.get("jaquetdroz_writer.jpg", "natural"),
                   1620, 505, 420, 620, alpha=a_jq, crop=(0.28, 0.0, 0.83, 0.68))

    def sc_SC20_fecho(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        self.draw_bg(canvas, "cosmos", t, cool=0.95)
        fade = 0.25 * (1.0 - 0.5 * ease(local / dur))
        draw_shader_rect(canvas, self.shaders["lattice"], W, H, [W, H, t, fade])
        self.draw_header(canvas, sc["title"], local, dur)

        # Horizonte aberto puro sem equações nem legenda
        a_im = min(ease(local / 1.2), ease((dur - local) / 0.6))
        draw_plate(canvas, self.assets.get("skia_v8_horizon.png", "natural"),
                   1410, 520, 740, 500, alpha=a_im, border_col=GOLD)

        # Perguntas em sequência contemplativa sobrepostas apenas à coluna esquerda limpa
        self.draw_beats(canvas, sc["beats"], local, dur, x=96, y=260, max_w=640, size=31)

    def sc_SC21_outro(self, canvas: skia.Canvas, sc: dict, t: float, local: float, dur: float) -> None:
        # Inverso exato da Intro: anéis a descomprimir/afastar e apagar para negro total
        self.draw_bg(canvas, "cosmos", t, cool=1.0)
        cx, cy = W * 0.5, H * 0.5
        a_all = min(ease(local / 0.8), ease((dur - local) / 1.4))
        decomp = 1.0 + 0.45 * ease(local / dur)
        for idx, (rad, spd, col, deg) in enumerate((
            (370, -0.10, GOLD, 220),
            (280, 0.16, ACCENT, 180),
            (190, -0.24, COLD, 200),
        )):
            r = rad * decomp
            ang = -local * spd + idx * 1.1
            p = skia.Paint(Color=skcol(col, 0.20 * a_all * (1.0 - ease(local / dur))),
                           Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True)
            canvas.drawArc(skia.Rect.MakeXYWH(cx - r, cy - r, r * 2, r * 2),
                           math.degrees(ang), deg, False, p)

        # Créditos & Greetz fiéis ao último slide
        a1 = min(ease((local - 0.4) / 0.8), ease((dur - local - 0.8) / 1.0))
        a2 = min(ease((local - 1.4) / 0.8), ease((dur - local - 0.5) / 1.0))
        self.tb.draw_block(canvas, "aiGenerated demo (antigravity + gemini H, deepseek, Hy4 + Skia)\ntexto e prompting · pmpfe",
                           cx, 250, "display", 26, BODY_INK, 1200, alpha=a1, align="center", line_height=1.45)
        self.tb.draw_line(canvas, "Inércia 2026", cx, 440, "display", 38, GOLD, alpha=a1, align="center")
        self.tb.draw_block(canvas, "Greetz cAmArAdAs\nicid\nsaruga\njeenio",
                           cx, 560, "display", 28, MUTED, 800, alpha=a2, align="center", line_height=1.45)
