"""Compositores Skia GPU e elementos cinéticos para TermoLLM v7."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import skia
from PIL import Image, ImageEnhance, ImageOps

from shaders_v7 import draw_shader_rect

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parent.parent.parent
W, H = 1920, 1080

# ── Paleta editorial & demoscene ───────────────────────────────────────────
OBSIDIAN = (13, 16, 22)      # #0D1016
PAPER = (242, 236, 224)      # #F2ECE0
INK = (21, 23, 26)           # #15171A
IVORY = (244, 240, 232)      # #F4F0E8
MUTED_DARK = (108, 101, 90)  # #6C655A
MUTED_LIGHT = (162, 168, 176)
ACCENT = (224, 90, 54)       # #E05A36 — óxido / calor
COLD = (111, 163, 184)       # #6FA3B8 — frio / informação
GOLD = (205, 164, 95)        # #CDA45F — latão / cames / trabalho


def skcol(rgb: tuple[int, int, int], alpha: float = 1.0) -> int:
    a = int(max(0.0, min(1.0, alpha)) * 255)
    return skia.Color(rgb[0], rgb[1], rgb[2], a)


def ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def ease_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 1.0 - (1.0 - u) ** 3


def clamp01(u: float) -> float:
    return max(0.0, min(1.0, u))


# ── Banco de fontes e texto ────────────────────────────────────────────────
class TypeBank:
    def __init__(self) -> None:
        fdir = ROOT / "build/fonts"
        self.tf = {
            "display": skia.Typeface.MakeFromFile(str(fdir / "SpaceGrotesk.ttf")),
            "sans": skia.Typeface.MakeFromFile(str(fdir / "Inter.ttf")),
            "sans_italic": skia.Typeface.MakeFromFile(str(fdir / "Inter-Italic.ttf")),
            "serif": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond.ttf")),
            "serif_bold": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond-SemiBold.ttf")),
            "serif_italic": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond-Italic.ttf")),
            "serif_bold_italic": skia.Typeface.MakeFromFile(str(fdir / "EBGaramond-SemiBoldItalic.ttf")),
        }
        self._fonts: dict[tuple[str, float], skia.Font] = {}

    def font(self, kind: str, size: float) -> skia.Font:
        key = (kind, round(size, 1))
        if key not in self._fonts:
            f = skia.Font(self.tf[kind], size)
            f.setSubpixel(True)
            f.setEdging(skia.Font.Edging.kAntiAlias)
            self._fonts[key] = f
        return self._fonts[key]

    def measure(self, text: str, kind: str, size: float, tracking: float = 0.0) -> float:
        if not text:
            return 0.0
        f = self.font(kind, size)
        return float(f.measureText(text)) + tracking * max(0, len(text) - 1)

    def wrap(self, text: str, kind: str, size: float, max_width: float,
             tracking: float = 0.0) -> list[str]:
        out: list[str] = []
        for para in text.split("\n"):
            cur = ""
            for w in para.split(" "):
                cand = f"{cur} {w}" if cur else w
                if self.measure(cand, kind, size, tracking) <= max_width or not cur:
                    cur = cand
                else:
                    out.append(cur)
                    cur = w
            if cur:
                out.append(cur)
        return out

    def draw_line(self, canvas: skia.Canvas, text: str, x: float, y: float,
                  kind: str, size: float, color: tuple[int, int, int],
                  alpha: float = 1.0, align: str = "left",
                  tracking: float = 0.0, shadow: bool = False) -> None:
        if alpha <= 0.004 or not text:
            return
        f = self.font(kind, size)
        w = self.measure(text, kind, size, tracking)
        x0 = x - w / 2.0 if align == "center" else (x - w if align == "right" else x)
        if shadow:
            sp = skia.Paint(Color=skcol((0, 0, 0), 0.55 * alpha), AntiAlias=True)
            sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4.0))
            self._emit_text(canvas, text, x0 + 1.0, y + 2.0, f, sp, tracking)
        p = skia.Paint(Color=skcol(color, alpha), AntiAlias=True)
        self._emit_text(canvas, text, x0, y, f, p, tracking)

    @staticmethod
    def _emit_text(canvas: skia.Canvas, text: str, x: float, y: float,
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
                   line_height: float = 1.28, tracking: float = 0.0,
                   shadow: bool = False) -> float:
        lines = self.wrap(text, kind, size, max_width, tracking)
        step = size * line_height
        for i, ln in enumerate(lines):
            self.draw_line(canvas, ln, x, y + i * step, kind, size, color,
                           alpha=alpha, align=align, tracking=tracking, shadow=shadow)
        return len(lines) * step


# ── Banco de imagens com proporção preservada ──────────────────────────────
def _pil_to_skia(im: Image.Image) -> tuple[skia.Image, np.ndarray]:
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.uint8).copy()
    # Premultiplicar RGB pelo canal alpha (requisito de kPremul_AlphaType no Skia)
    a = arr[..., 3:4].astype(np.float32) / 255.0
    arr[..., :3] = (arr[..., :3].astype(np.float32) * a).astype(np.uint8)
    s_img = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)
    return s_img, arr


class AssetBank:
    def __init__(self) -> None:
        self._raw_cache: dict[tuple[str, str], tuple[skia.Image, np.ndarray]] = {}

    @staticmethod
    def _find_path(name: str) -> Path:
        for sub in ("raw", "derived", ""):
            p = ROOT / "assets" / sub / name if sub else ROOT / "assets" / name
            if p.is_file():
                return p
        raise FileNotFoundError(f"Asset não encontrado: {name}")

    def get(self, name: str, mode: str = "natural") -> skia.Image:
        """mode: 'natural' | 'duotone' | 'sig_dark' | 'sig_light'."""
        key = (name, mode)
        if key not in self._raw_cache:
            p = self._find_path(name)
            im = Image.open(p)
            # Limitar dimensão máxima a 2400 px mantendo proporção exacta
            if max(im.size) > 2400:
                s = 2400.0 / max(im.size)
                im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))),
                               Image.Resampling.LANCZOS)
            if mode == "duotone":
                g = ImageOps.grayscale(im.convert("RGB"))
                g = ImageOps.autocontrast(g, cutoff=0.4)
                g = ImageEnhance.Contrast(g).enhance(1.06)
                im = ImageOps.colorize(g, black=(22, 20, 18), mid=(130, 121, 109),
                                       white=(245, 239, 228)).convert("RGBA")
            elif mode in ("sig_dark", "sig_light"):
                # Extrair traço escuro da assinatura para máscara RGBA nítida
                rgba = im.convert("RGBA")
                arr = np.asarray(rgba, dtype=np.float32)
                lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])
                alpha = arr[..., 3]
                # Se tiver fundo branco opaco, usar luminância inversa; se transparente, usar alpha
                ink_mask = np.clip((220.0 - lum) / 140.0, 0.0, 1.0) * (alpha / 255.0)
                if np.max(alpha) > 0 and np.mean(alpha < 20) > 0.3:
                    ink_mask = np.maximum(ink_mask, alpha / 255.0)
                col = INK if mode == "sig_dark" else IVORY
                out = np.zeros_like(arr, dtype=np.uint8)
                out[..., 0] = col[0]
                out[..., 1] = col[1]
                out[..., 2] = col[2]
                out[..., 3] = np.clip(ink_mask * 255.0, 0, 255).astype(np.uint8)
                im = Image.fromarray(out, "RGBA")
            else:
                im = im.convert("RGBA")
            self._raw_cache[key] = _pil_to_skia(im)
        return self._raw_cache[key][0]


# ── Primitivas de desenho Skia ─────────────────────────────────────────────
def draw_diamond(canvas: skia.Canvas, cx: float, cy: float, r: float,
                 color: tuple[int, int, int] = ACCENT, alpha: float = 1.0) -> None:
    path = skia.Path()
    path.moveTo(cx, cy - r)
    path.lineTo(cx + r, cy)
    path.lineTo(cx, cy + r)
    path.lineTo(cx - r, cy)
    path.close()
    canvas.drawPath(path, skia.Paint(Color=skcol(color, alpha), AntiAlias=True))


def draw_rule(canvas: skia.Canvas, x0: float, y0: float, x1: float, y1: float,
              color: tuple[int, int, int], width: float = 2.0,
              alpha: float = 1.0) -> None:
    p = skia.Paint(Color=skcol(color, alpha), StrokeWidth=width,
                   Style=skia.Paint.kStroke_Style, AntiAlias=True,
                   StrokeCap=skia.Paint.kRound_Cap)
    canvas.drawLine(x0, y0, x1, y1, p)


def draw_cover(canvas: skia.Canvas, img: skia.Image,
               dst: tuple[float, float, float, float],
               zoom: float = 1.0, fx: float = 0.5, fy: float = 0.5,
               alpha: float = 1.0, darken: float = 0.0,
               crop: tuple[float, float, float, float] | None = None) -> None:
    """Desenha imagem em modo 'cover' preservando SEMPRE a proporção 1:1 dos pixéis."""
    dx, dy, dw, dh = dst
    iw, ih = float(img.width()), float(img.height())
    sx0, sy0, sw, sh = (0.0, 0.0, iw, ih) if crop is None else (
        crop[0] * iw, crop[1] * ih, (crop[2] - crop[0]) * iw, (crop[3] - crop[1]) * ih
    )
    dst_ar = dw / dh
    src_ar = sw / sh
    if src_ar > dst_ar:
        # Fonte mais larga: ajustar largura ao aspect ratio do destino
        fit_h = sh / zoom
        fit_w = fit_h * dst_ar
    else:
        fit_w = sw / zoom
        fit_h = fit_w / dst_ar

    cx = sx0 + fx * sw
    cy = sy0 + fy * sh
    rx0 = max(sx0, min(sx0 + sw - fit_w, cx - fit_w * 0.5))
    ry0 = max(sy0, min(sy0 + sh - fit_h, cy - fit_h * 0.5))

    paint = skia.Paint(Alphaf=alpha)
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    canvas.save()
    canvas.clipRect(skia.Rect.MakeXYWH(dx, dy, dw, dh))
    canvas.drawImageRect(
        img,
        skia.Rect.MakeXYWH(rx0, ry0, fit_w, fit_h),
        skia.Rect.MakeXYWH(dx, dy, dw, dh),
        samp, paint,
    )
    if darken > 0.001:
        canvas.drawRect(
            skia.Rect.MakeXYWH(dx, dy, dw, dh),
            skia.Paint(Color=skcol((8, 10, 14), darken * alpha)),
        )
    canvas.restore()


def draw_plate(canvas: skia.Canvas, img: skia.Image,
               cx: float, cy: float, max_w: float, max_h: float,
               alpha: float = 1.0, shadow: bool = True,
               border_col: tuple[int, int, int] | None = None,
               crop: tuple[float, float, float, float] | None = None,
               highlight: tuple[float, float, float, float] | None = None,
               hi_alpha: float = 0.0) -> tuple[float, float, float, float]:
    """Desenha chapa/fac-símile centrada em (cx, cy) sem deformar proporções."""
    iw, ih = float(img.width()), float(img.height())
    sx0, sy0, sw, sh = (0.0, 0.0, iw, ih) if crop is None else (
        crop[0] * iw, crop[1] * ih, (crop[2] - crop[0]) * iw, (crop[3] - crop[1]) * ih
    )
    scale = min(max_w / sw, max_h / sh)
    dw, dh = sw * scale, sh * scale
    x0, y0 = cx - dw * 0.5, cy - dh * 0.5
    rect = skia.Rect.MakeXYWH(x0, y0, dw, dh)

    if shadow and alpha > 0.05:
        sp = skia.Paint(Color=skcol((0, 0, 0), 0.24 * alpha), AntiAlias=True)
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22.0))
        canvas.drawRect(skia.Rect.MakeXYWH(x0 + 4, y0 + 14, dw, dh), sp)

    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    canvas.drawImageRect(img, skia.Rect.MakeXYWH(sx0, sy0, sw, sh), rect, samp,
                         skia.Paint(Alphaf=alpha))

    if highlight is not None and hi_alpha > 0.01:
        hx0, hy0, hx1, hy1 = highlight
        hrect = skia.Rect.MakeXYWH(x0 + hx0 * dw, y0 + hy0 * dh,
                                   (hx1 - hx0) * dw, (hy1 - hy0) * dh)
        # Escurecer suave fora da zona destacada via EvenOdd path
        outer = skia.Path()
        outer.addRect(rect)
        outer.addRect(hrect)
        outer.setFillType(skia.PathFillType.kEvenOdd)
        canvas.drawPath(outer, skia.Paint(Color=skcol((18, 16, 14), 0.36 * hi_alpha * alpha)))
        # Realce de linha de acento na margem esquerda do destaque
        draw_rule(canvas, hrect.left() - 6, hrect.top(), hrect.left() - 6, hrect.bottom(),
                  ACCENT, width=3.5, alpha=hi_alpha * alpha)

    if border_col is not None:
        bp = skia.Paint(Color=skcol(border_col, 0.35 * alpha),
                        Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True)
        canvas.drawRect(rect, bp)
    return (x0, y0, dw, dh)


def draw_signature_reveal(canvas: skia.Canvas, sig: skia.Image,
                          x: float, y: float, max_w: float, max_h: float,
                          progress: float, alpha: float = 1.0) -> None:
    """Revela um autógrafo real da esquerda para a direita."""
    p = clamp01(progress)
    if p <= 0.005 or alpha <= 0.005:
        return
    scale = min(max_w / sig.width(), max_h / sig.height())
    dw, dh = sig.width() * scale, sig.height() * scale
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    canvas.save()
    canvas.clipRect(skia.Rect.MakeXYWH(x, y, dw * ease(p), dh))
    canvas.drawImageRect(sig, skia.Rect.MakeWH(sig.width(), sig.height()),
                         skia.Rect.MakeXYWH(x, y, dw, dh), samp,
                         skia.Paint(Alphaf=0.88 * alpha))
    canvas.restore()


def draw_label(canvas: skia.Canvas, tb: TypeBank, name: str, note: str,
               x: float, y: float, dark_bg: bool = False,
               spec: bool = False, alpha: float = 1.0,
               max_width: float = 640.0) -> float:
    c_name = IVORY if dark_bg else INK
    c_note = MUTED_LIGHT if dark_bg else MUTED_DARK
    draw_rule(canvas, x, y, x + 36, y, ACCENT, width=3.0, alpha=alpha)
    cy = y + 36
    tb.draw_line(canvas, name, x, cy, "display", 34, c_name, alpha=alpha)
    cy += 38
    if note:
        nx = x
        if spec:
            draw_diamond(canvas, x + 6, cy - 7, 5.5, ACCENT, alpha=alpha)
            nx = x + 22
        h_note = tb.draw_block(canvas, note, nx, cy,
                               "sans_italic" if spec else "sans", 22, c_note,
                               max_width - (nx - x), alpha=alpha, line_height=1.32)
        cy += h_note
    return cy - y


# ── Cenas ──────────────────────────────────────────────────────────────────
class SceneRenderer:
    def __init__(self, assets: AssetBank, tb: TypeBank,
                 shaders: dict[str, skia.RuntimeEffect], gas_sim: dict) -> None:
        self.assets = assets
        self.tb = tb
        self.shaders = shaders
        self.gas = gas_sim

    def bg_paper(self, canvas: skia.Canvas, t: float, vignette: float = 0.05) -> None:
        draw_shader_rect(
            canvas, self.shaders["paper"], W, H,
            [W, H, t, PAPER[0] / 255.0, PAPER[1] / 255.0, PAPER[2] / 255.0, vignette, 0.016],
        )

    def bg_cosmos(self, canvas: skia.Canvas, t: float, cool: float = 0.2) -> None:
        draw_shader_rect(canvas, self.shaders["cosmos"], W, H, [W, H, t, cool])

    def bg_heat(self, canvas: skia.Canvas, t: float, intensity: float = 1.0) -> None:
        draw_shader_rect(canvas, self.shaders["heat"], W, H, [W, H, t, intensity])

    def bg_lattice(self, canvas: skia.Canvas, t: float, fade: float = 1.0) -> None:
        draw_shader_rect(canvas, self.shaders["lattice"], W, H, [W, H, t, fade])

    def top_tag(self, canvas: skia.Canvas, text: str, dark_bg: bool, alpha: float = 1.0) -> None:
        col = MUTED_LIGHT if dark_bg else MUTED_DARK
        self.tb.draw_line(canvas, text.upper(), 96, 54, "sans", 14, col,
                          alpha=0.88 * alpha, tracking=2.6)

    def draw_with_sub(self, canvas: skia.Canvas, base: str, sub: str, suffix: str,
                      x: float, y: float, kind: str, size: float,
                      color: tuple[int, int, int], alpha: float = 1.0,
                      tracking: float = 0.0) -> None:
        """Desenha texto com subscrito tipográfico verdadeiro (ex.: Tₕ, k_B)."""
        self.tb.draw_line(canvas, base, x, y, kind, size, color, alpha=alpha, tracking=tracking)
        w1 = self.tb.measure(base, kind, size, tracking) + 2.0
        sub_sz = size * 0.58
        self.tb.draw_line(canvas, sub, x + w1, y + size * 0.16, kind, sub_sz, color, alpha=alpha)
        if suffix:
            w2 = self.tb.measure(sub, kind, sub_sz) + 3.0
            self.tb.draw_line(canvas, suffix, x + w1 + w2, y, kind, size, color, alpha=alpha, tracking=tracking)

    def footer(self, canvas: skia.Canvas, text: str, dark_bg: bool, alpha: float = 1.0) -> None:
        if not text:
            return
        col = MUTED_LIGHT if dark_bg else MUTED_DARK
        self.tb.draw_line(canvas, text, 96, 1044, "sans", 14, col,
                          alpha=0.62 * alpha, shadow=dark_bg)

    # ── S00: Título ──
    def s00_title(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_cosmos(canvas, t, cool=0.12)
        # Astrolábio / engrenagem geométrica subtil à direita
        cx, cy = 1460.0, 520.0
        for idx, (rad, spd, col) in enumerate(((320, 0.12, GOLD), (235, -0.22, ACCENT), (150, 0.35, COLD))):
            ang = t * spd + idx * 1.1
            p = skia.Paint(Color=skcol(col, 0.24), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=1.6, AntiAlias=True)
            canvas.drawArc(skia.Rect.MakeXYWH(cx - rad, cy - rad, rad * 2, rad * 2),
                           math.degrees(ang), 235, False, p)
            px = cx + rad * math.cos(ang)
            py = cy + rad * math.sin(ang)
            canvas.drawCircle(px, py, 4.0, skia.Paint(Color=skcol(col, 0.55), AntiAlias=True))

        a = ease(min(1.0, t / 0.8))
        self.tb.draw_line(canvas, "ENSAIO AUDIOVISUAL · INÉRCIA 2026 · FCUL/LEBB",
                          120, 310, "sans", 15, GOLD, alpha=0.85 * a, tracking=3.0)
        draw_rule(canvas, 120, 342, 120 + 72 * a, 342, ACCENT, width=3.5, alpha=a)
        self.tb.draw_line(canvas, "O LIMITE E A SETA", 120, 465, "display", 104,
                          IVORY, alpha=a, tracking=1.0)
        self.tb.draw_line(canvas, "das máquinas de vapor às máquinas que pensam",
                          124, 530, "serif_italic", 38, MUTED_LIGHT, alpha=0.92 * a)
        return True, ""

    # ── S01: Cosmos t0 -> Terra (3.5..12.0) ──
    def s01_cosmos_t0(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        local = t - 3.5
        self.bg_cosmos(canvas, t, cool=0.15 + 0.55 * u)

        # Transição espacial limpa à esquerda: CMB -> DeepField -> Earth (círculo mascarado)
        cx, cy, rad = 540.0, 500.0, 325.0
        canvas.save()
        clip_p = skia.Path()
        clip_p.addCircle(cx, cy, rad)
        canvas.clipPath(clip_p, doAntiAlias=True)
        if local < 3.4:
            a1 = 1.0 - ease((local - 2.4) / 1.0) if local > 2.4 else 1.0
            draw_cover(canvas, self.assets.get("cmb.jpg"),
                       (cx - rad, cy - rad, rad * 2, rad * 2),
                       zoom=1.05 + 0.08 * u, fx=0.5, fy=0.5, alpha=a1)
        if 2.2 < local < 6.4:
            a2 = ease((local - 2.2) / 0.9) * (1.0 - ease((local - 5.3) / 1.1) if local > 5.3 else 1.0)
            draw_cover(canvas, self.assets.get("deepfield.jpg"),
                       (cx - rad, cy - rad, rad * 2, rad * 2),
                       zoom=1.0 + 0.14 * clamp01((local - 2.2) / 4.0), alpha=a2)
        if local > 5.1:
            a3 = ease((local - 5.1) / 1.0)
            draw_cover(canvas, self.assets.get("earth.jpg"),
                       (cx - rad, cy - rad, rad * 2, rad * 2),
                       zoom=1.04, alpha=a3)
        canvas.restore()

        # Anel de relógio astronómico em torno do disco
        canvas.drawCircle(cx, cy, rad + 16,
                          skia.Paint(Color=skcol(GOLD, 0.30), Style=skia.Paint.kStroke_Style,
                                     StrokeWidth=1.5, AntiAlias=True))
        sweep_ang = -90.0 + ease(u) * 360.0
        canvas.drawArc(skia.Rect.MakeXYWH(cx - rad - 16, cy - rad - 16, (rad + 16) * 2, (rad + 16) * 2),
                       -90.0, sweep_ang + 90.0, False,
                       skia.Paint(Color=skcol(ACCENT, 0.85), Style=skia.Paint.kStroke_Style,
                                  StrokeWidth=3.0, AntiAlias=True))

        # Contador logarítmico contínuo à direita
        log_age = 10.14 * (1.0 - ease(u))  # 13,8 Ga (~10^10.14) -> ~1 ano
        if log_age > 9.3:
            val_str = f"{10**(log_age - 9.0):.1f}"
            unit_str = "MIL MILHÕES DE ANOS"
            sub_str = "radiação cósmica de fundo · ~13,8 Ga"
        elif log_age > 6.0:
            val_str = f"{10**(log_age - 6.0):.0f}"
            unit_str = "MILHÕES DE ANOS"
            sub_str = "galáxias · formação estelar"
        else:
            val_str = "4,5" if local < 7.0 else "0,0"
            unit_str = "MIL MILHÕES DE ANOS" if local < 7.0 else "TERRA · PRESENTE HISTÓRICO"
            sub_str = "sistema solar · Terra (Apollo 17, 1972)"

        self.top_tag(canvas, "PRÓLOGO · O TEMPO CÓSMICO", dark_bg=True)
        draw_rule(canvas, 1020, 315, 1068, 315, ACCENT, width=3.0)
        self.tb.draw_line(canvas, val_str, 1020, 470, "display", 148, IVORY)
        self.tb.draw_line(canvas, unit_str, 1024, 520, "sans", 16, GOLD, tracking=2.8)
        self.tb.draw_line(canvas, sub_str, 1024, 575, "sans", 24, MUTED_LIGHT)
        return True, "NASA / WMAP · ESA Hubble · Apollo 17 · domínio público"

    # ── S02: Relógio 1789 & Díptico Paris/Mar (12.0..22.0) ──
    def s02_clock1789(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        local = t - 12.0
        if local < 4.4:
            a_clk = 1.0 - ease((local - 3.4) / 1.0) if local > 3.4 else 1.0
            draw_plate(canvas, self.assets.get("clock.jpg", "duotone"), 460, 460, 560, 680,
                       alpha=a_clk)
            # Pêndulo animado em latão à direita
            px, py = 1140.0, 210.0
            swing = 0.26 * math.sin(local * 3.14159)
            bx = px + 240 * math.sin(swing)
            by = py + 240 * math.cos(swing)
            draw_rule(canvas, px, py, bx, by, MUTED_DARK, width=2.5, alpha=0.8 * a_clk)
            canvas.drawCircle(bx, by, 18.0, skia.Paint(Color=skcol(GOLD, 0.95 * a_clk), AntiAlias=True))
            canvas.drawCircle(bx, by, 18.0, skia.Paint(Color=skcol(INK, 0.35 * a_clk), Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))
            self.tb.draw_line(canvas, "1789", 1040, 635, "display", 128, ACCENT, alpha=a_clk)
            self.tb.draw_line(canvas, "PENDULE LEPAUTE · PARIS, SÉC. XVIII",
                              1044, 680, "sans", 16, MUTED_DARK, alpha=a_clk, tracking=2.4)
            foot = "Pendule Lepaute: Jean-Antoine Lepaute / Musée du Louvre · domínio público"
        else:
            a_dip = ease((local - 4.4) / 0.8)
            draw_plate(canvas, self.assets.get("guillotine.jpg", "duotone"), 520, 440, 740, 520,
                       alpha=a_dip)
            self.tb.draw_line(canvas, "Paris, 1792 · Revolução", 150, 755, "serif_italic", 25, INK, alpha=a_dip)
            draw_plate(canvas, self.assets.get("ship.jpg", "duotone"), 1400, 440, 740, 520,
                       alpha=a_dip)
            self.tb.draw_line(canvas, "Comércio e navegação · séc. XVIII", 1030, 755, "serif_italic", 25, INK, alpha=a_dip)
            foot = "Guilhotina: Musée Carnavalet · CC0 · Navio: Rijksmuseum · CC0"

        self.top_tag(canvas, "PRÓLOGO · MEDIR O TEMPO", dark_bg=False)
        return False, foot

    # ── S03: Vaucanson (22.0..32.0) ──
    def s03_vaucanson(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO I · O IMAGINÁRIO DOS AUTÓMATOS", dark_bg=False)
        local = t - 22.0
        # Esquerda: gravura Jouets mécaniques; Direita: Pato + fac-símile 1742
        draw_plate(canvas, self.assets.get("vaucanson_toys.jpg", "duotone"),
                   470, 480 + 12 * math.sin(u * math.pi), 660, 720)
        if local < 4.5:
            a1 = 1.0
            draw_plate(canvas, self.assets.get("vaucanson_duck2.jpg", "duotone"), 1360, 390, 620, 450, alpha=a1)
            draw_label(canvas, self.tb, "Jacques de Vaucanson (1709–1782)",
                       "O pato digeridor, c. 1739 · teatro mecânico com compartimento oculto",
                       960, 670, dark_bg=False, max_width=780)
        else:
            a2 = ease((local - 4.5) / 0.7)
            draw_plate(canvas, self.assets.get("vaucanson_duck2.jpg", "duotone"), 1550, 290, 340, 300, alpha=a2)
            draw_plate(canvas, self.assets.get("vaucanson_1742_p22_imitation.png", "duotone"),
                       1280, 560, 740, 250, alpha=a2, highlight=(0.0, 0.15, 1.0, 0.85), hi_alpha=ease((local - 5.2) / 1.0))
            self.tb.draw_line(canvas, "«Só pretendo imitar o mecanismo dessa acção.»",
                              915, 745, "serif_italic", 30, INK, alpha=a2)
            self.tb.draw_line(canvas, "Vaucanson, 1742 (trad. do mémoire de 1738), p. 22 · trad. própria",
                              915, 785, "sans", 16, MUTED_DARK, alpha=a2)
        return False, "Gravura toys: autor desconhecido · pato: A. Konby (?) · fac-símile: Internet Archive · domínio público"

    # ── S04: Jaquet-Droz + Cames animadas (32.0..43.0) ──
    def s04_jaquet(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_heat(canvas, t, intensity=0.45)
        self.top_tag(canvas, "ATO I · O PROGRAMA EM METAL", dark_bg=True)
        local = t - 32.0
        # Esquerda: retrato 3:4 intacto sem qualquer achatamento! Pan suave do rosto para a pena
        draw_cover(canvas, self.assets.get("jaquetdroz_writer.jpg"),
                   (96, 100, 760, 770), zoom=1.18 + 0.14 * u,
                   fx=0.52, fy=0.34 + 0.24 * ease(u), alpha=1.0)
        canvas.drawRect(skia.Rect.MakeXYWH(96, 100, 760, 770),
                        skia.Paint(Color=skcol(GOLD, 0.35), Style=skia.Paint.kStroke_Style,
                                   StrokeWidth=1.5, AntiAlias=True))

        # Direita: 3 cames mecânicas vectoriais a rodar + seguidor a desenhar traço
        cx, cy = 1220.0, 355.0
        theta = local * 1.15
        for idx, (r_base, amp, lobes, col) in enumerate(((128, 16, 5, GOLD), (90, 12, 3, ACCENT), (52, 8, 4, COLD))):
            path = skia.Path()
            for k in range(121):
                ang = (k / 120.0) * 2.0 * math.pi
                r = r_base + amp * math.sin(lobes * ang + theta * (1 + 0.2 * idx))
                px = cx + r * math.cos(ang)
                py = cy + r * math.sin(ang)
                if k == 0:
                    path.moveTo(px, py)
                else:
                    path.lineTo(px, py)
            path.close()
            canvas.drawPath(path, skia.Paint(Color=skcol(col, 0.22), AntiAlias=True))
            canvas.drawPath(path, skia.Paint(Color=skcol(col, 0.90), Style=skia.Paint.kStroke_Style,
                                             StrokeWidth=2.2, AntiAlias=True))
        canvas.drawCircle(cx, cy, 8, skia.Paint(Color=skcol(IVORY, 0.85), AntiAlias=True))

        # Braço seguidor e traço cursivo animado
        r_top = 128 + 16 * math.sin(5 * (-math.pi / 2) + theta)
        fx, fy = cx, cy - r_top
        canvas.drawCircle(fx, fy, 6, skia.Paint(Color=skcol(ACCENT, 1.0), AntiAlias=True))
        draw_rule(canvas, fx, fy, 1460, 290, GOLD, width=2.5)
        draw_rule(canvas, 1460, 290, 1520, 390, IVORY, width=2.5)
        # Traço cursivo gerado pelas cames
        trace = skia.Path()
        n_pts = max(2, int(clamp01(local / 9.0) * 140))
        for k in range(n_pts):
            s = k / 140.0
            tx = 1480 + s * 320
            ty = 415 + 22 * math.sin(s * 14.0) + 10 * math.cos(s * 23.0)
            if k == 0:
                trace.moveTo(tx, ty)
            else:
                trace.lineTo(tx, ty)
        canvas.drawPath(trace, skia.Paint(Color=skcol(ACCENT, 0.95), Style=skia.Paint.kStroke_Style,
                                          StrokeWidth=3.0, AntiAlias=True))

        draw_label(canvas, self.tb, "Jaquet-Droz · O Escritor (c. 1770)",
                   "Cames: discos com saliências que guiam a pena — um programa gravado em metal (antepassado conceptual, não técnico).",
                   960, 620, dark_bg=True, max_width=840)
        return True, "Foto do Escritor: Gre regiment · CC BY-SA 4.0"

    # ── S05: La Mettrie vs Paley (43.0..50.5) ──
    def s05_lam_paley(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO I · ESPELHO DO HOMEM E DE DEUS", dark_bg=False)
        local = t - 43.0
        a_l = ease(min(1.0, local / 0.7))
        a_r = ease(clamp01((local - 2.6) / 0.8))

        # Esquerda: La Mettrie (1747/1748)
        draw_plate(canvas, self.assets.get("lamettrie.jpg", "duotone"), 320, 310, 280, 340, alpha=a_l)
        draw_label(canvas, self.tb, "La Mettrie (1709–1751)", "L’Homme machine, 1747 (scan 1748, p. 7)",
                   490, 195, dark_bg=False, alpha=a_l, max_width=400)
        draw_plate(canvas, self.assets.get("lamettrie_1748_p7_quote.png", "duotone"),
                   500, 620, 680, 210, alpha=a_l)
        self.tb.draw_block(canvas, "«O homem é uma máquina tão composta que não se pode definir de imediato.»",
                           160, 775, "serif_italic", 23, INK, 720, alpha=a_l)

        draw_rule(canvas, 960, 140, 960, 840, MUTED_DARK, width=1.2, alpha=0.35)

        # Direita: William Paley (1802)
        draw_plate(canvas, self.assets.get("paley.jpg", "duotone"), 1190, 310, 280, 340, alpha=a_r)
        draw_label(canvas, self.tb, "William Paley (1743–1805)", "Natural Theology, 1802, p. 3",
                   1360, 195, dark_bg=False, alpha=a_r, max_width=400)
        draw_plate(canvas, self.assets.get("paley_1802_p3_watchmaker.png", "duotone"),
                   1410, 620, 680, 210, alpha=a_r)
        self.tb.draw_block(canvas, "«O relógio devia ter um relojoeiro: alguém o fez para o fim que serve.»",
                           1070, 775, "serif_italic", 23, INK, 720, alpha=a_r)

        return False, "La Mettrie: Rijksmuseum · CC0 · Paley: George Romney (NPG) · fac-símiles: Internet Archive · domínio público"

    # ── S06: Dobradiça especulativa (50.5..56.0) ──
    def s06_hinge1(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_cosmos(canvas, t, cool=0.45)
        draw_cover(canvas, self.assets.get("jaquetdroz_writer.jpg"),
                   (0, 0, W, H), zoom=1.08, fx=0.5, fy=0.38, alpha=0.14)
        a = ease(min(1.0, (t - 50.5) / 0.9))
        draw_diamond(canvas, 220, 412, 8.0, ACCENT, alpha=a)
        self.tb.draw_block(canvas, "Se uma máquina imita a vida,\no que a distingue de nós?",
                           255, 430, "serif_italic", 68, IVORY, 1400, alpha=a, line_height=1.24)
        self.tb.draw_line(canvas, "INTERPRETAÇÃO · SÉCULO XVIII", 255, 620, "sans", 15,
                          GOLD, alpha=0.8 * a, tracking=2.8)
        return True, "Gre regiment · CC BY-SA 4.0"

    # ── S07: Watt & O Vapor (56.0..67.0) ──
    def s07_watt(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        local = t - 56.0
        if local < 5.5:
            self.bg_heat(canvas, t, intensity=0.9)
            draw_cover(canvas, self.assets.get("watt_painting.jpg"), (0, 0, W, H),
                       zoom=1.02 + 0.08 * (local / 5.5), fx=0.48, fy=0.46,
                       alpha=0.88, darken=0.28)
            self.top_tag(canvas, "ATO II · A PRÁTICA ANTES DA TEORIA", dark_bg=True)
            draw_label(canvas, self.tb, "A máquina a vapor",
                       "A técnica industrial chegou antes de haver física que explicasse o calor.",
                       120, 740, dark_bg=True, max_width=780)
            return True, "James Eckford Lauder, James Watt and the Steam Engine · domínio público"
        else:
            self.bg_paper(canvas, t)
            a = ease((local - 5.5) / 0.7)
            self.top_tag(canvas, "ATO II · JAMES WATT", dark_bg=False, alpha=a)
            draw_plate(canvas, self.assets.get("watt.jpg", "duotone"), 1420, 470, 560, 680, alpha=a)
            draw_label(canvas, self.tb, "James Watt (1736–1819)",
                       "O condensador separado poupava o arrefecimento do cilindro principal.",
                       130, 220, dark_bg=False, alpha=a, max_width=760)
            draw_signature_reveal(canvas, self.assets.get("sig_watt.png", "sig_dark"),
                                  130, 410, 420, 120, (local - 6.2) / 2.2, alpha=a)
            # Pequeno esquema animado do cilindro + condensador separado
            p = clamp01((local - 6.0) / 4.5)
            pist_y = 635 + 28 * math.sin(p * 4.0 * math.pi)
            canvas.drawRect(skia.Rect.MakeXYWH(130, 590, 150, 150),
                            skia.Paint(Color=skcol(ACCENT, 0.16 * a), AntiAlias=True))
            canvas.drawRect(skia.Rect.MakeXYWH(130, 590, 150, 150),
                            skia.Paint(Color=skcol(ACCENT, 0.85 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5))
            canvas.drawRect(skia.Rect.MakeXYWH(136, pist_y, 138, 18),
                            skia.Paint(Color=skcol(INK, 0.85 * a)))
            draw_rule(canvas, 280, 680, 400, 680, MUTED_DARK, width=3.0, alpha=a)
            canvas.drawRect(skia.Rect.MakeXYWH(400, 635, 130, 105),
                            skia.Paint(Color=skcol(COLD, 0.20 * a)))
            canvas.drawRect(skia.Rect.MakeXYWH(400, 635, 130, 105),
                            skia.Paint(Color=skcol(COLD, 0.90 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5))
            self.tb.draw_line(canvas, "CILINDRO QUENTE", 130, 775, "sans", 13, ACCENT, alpha=a, tracking=1.8)
            self.tb.draw_line(canvas, "CONDENSADOR FRIO", 400, 775, "sans", 13, COLD, alpha=a, tracking=1.8)
            return False, "Retrato: Henry Howard · assinatura: James Watt · domínio público"

    # ── S08: Lazare Carnot (67.0..76.5) ──
    def s08_lazare(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO II · DA MECÂNICA DOS CHOQUES AO VAPOR", dark_bg=False)
        local = t - 67.0
        draw_plate(canvas, self.assets.get("lazare_carnot.jpg", "duotone"), 1470, 440, 520, 640)
        draw_plate(canvas, self.assets.get("lcarnot_1803_title.png", "duotone"), 290, 390, 320, 440)
        draw_label(canvas, self.tb, "Lazare Carnot (1753–1823)",
                   "Engenheiro e matemático, 1803", 500, 210, dark_bg=False, max_width=620)
        draw_signature_reveal(canvas, self.assets.get("sig_lazare.png", "sig_dark"),
                              500, 330, 340, 95, local / 2.2)
        draw_plate(canvas, self.assets.get("lcarnot_1803_p255_choc.png", "duotone"),
                   770, 540, 540, 170,
                   highlight=(0.0, 0.30, 1.0, 0.95), hi_alpha=ease(local / 1.5))
        self.tb.draw_line(canvas, "«Sempre que há choque, há perda de forças vivas.» (1803, p. 255)",
                          130, 700, "serif_italic", 25, INK)
        # Especulação marcada com ◇ a partir de t=73s
        if local > 5.5:
            ae = ease((local - 5.5) / 0.7)
            draw_diamond(canvas, 138, 763, 6.0, ACCENT, alpha=ae)
            self.tb.draw_line(canvas, "Talvez tenha procurado nas máquinas a vapor um limite semelhante.",
                              156, 770, "sans_italic", 22, ACCENT, alpha=ae)
        return False, "Retrato: Louis-Léopold Boilly · fac-símile: Internet Archive · domínio público"

    # ── S09: Sadi Carnot 1824 (76.5..84.0) ──
    def s09_sadi1824(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO II · A PERGUNTA DE 1824", dark_bg=False)
        local = t - 76.5
        draw_plate(canvas, self.assets.get("sadi_carnot.jpg", "duotone"), 1410, 460, 540, 680)
        draw_plate(canvas, self.assets.get("carnot_1824_title.png", "duotone"), 320, 470, 380, 540)
        draw_label(canvas, self.tb, "Sadi Carnot (1796–1832)",
                   "Réflexions sur la puissance motrice du feu · Paris, Junho de 1824",
                   570, 260, dark_bg=False, max_width=520)
        draw_signature_reveal(canvas, self.assets.get("sig_sadi.png", "sig_dark"),
                              570, 440, 360, 115, local / 2.4)
        self.tb.draw_block(canvas, "A grande viragem: deixar de perguntar como fazer um motor e perguntar qual o limite de todos.",
                           570, 610, "serif_italic", 26, INK, 510, alpha=ease((local - 1.2) / 1.0))
        return False, "Retrato: Louis-Léopold Boilly, 1813 · folha de rosto: Internet Archive · domínio público"

    # ── S10: Citação Sadi Carnot p. 38 (84.0..96.0) ──
    def s10_carnot_q(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t, vignette=0.07)
        self.top_tag(canvas, "ATO III · A ABSTRACÇÃO", dark_bg=False)
        local = t - 84.0
        hi = ease(local / 1.8)
        draw_plate(canvas, self.assets.get("carnot_1824_p38_quote.png", "duotone"),
                   W * 0.5, 340, 1480, 420,
                   highlight=(0.02, 0.22, 0.98, 0.95), hi_alpha=hi)
        a_tr = ease(clamp01((local - 0.5) / 1.0))
        self.tb.draw_block(
            canvas,
            "«A potência motriz do calor é independente dos agentes empregados para a realizar;\n"
            "a sua quantidade é fixada unicamente pelas temperaturas dos corpos entre os quais\n"
            "se faz, em último resultado, o transporte do calórico.»",
            W * 0.5, 625, "serif_italic", 33, INK, 1460, alpha=a_tr, align="center", line_height=1.34,
        )
        self.tb.draw_line(canvas, "Sadi Carnot, Réflexions…, 1824, p. 38 · tradução própria",
                          W * 0.5, 795, "sans", 16, MUTED_DARK, alpha=a_tr, align="center")
        return False, "Sadi Carnot, Réflexions sur la puissance motrice du feu, 1824, p. 38 · Internet Archive · domínio público"

    # ── S11: Fluxo de Calor Quente -> Trabalho + Frio (96.0..108.5) ──
    def s11_heatflow(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_heat(canvas, t, intensity=0.85)
        self.top_tag(canvas, "ATO III · O LIMITE UNIVERSAL", dark_bg=True)
        local = t - 96.0

        # Reservatório Quente (topo) e Frio (base)
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(280, 150, 960, 100), 12, 12),
                         skia.Paint(Color=skcol(ACCENT, 0.22), AntiAlias=True))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(280, 150, 960, 100), 12, 12),
                         skia.Paint(Color=skcol(ACCENT, 0.92), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5, AntiAlias=True))
        self.draw_with_sub(canvas, "FONTE QUENTE · T", "H", "", 320, 210, "display", 26, IVORY, tracking=2.0)

        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(280, 690, 960, 100), 12, 12),
                         skia.Paint(Color=skcol(COLD, 0.22), AntiAlias=True))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(280, 690, 960, 100), 12, 12),
                         skia.Paint(Color=skcol(COLD, 0.92), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5, AntiAlias=True))
        self.draw_with_sub(canvas, "FONTE FRIA · T", "C", "", 320, 750, "display", 26, IVORY, tracking=2.0)

        # Nó central rotativo (máquina ideal)
        mx, my = 760.0, 470.0
        canvas.drawCircle(mx, my, 82, skia.Paint(Color=skcol(OBSIDIAN, 0.95), AntiAlias=True))
        canvas.drawCircle(mx, my, 82, skia.Paint(Color=skcol(GOLD, 0.85), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5, AntiAlias=True))
        for k in range(3):
            ang = local * 2.1 + k * (2.0 * math.pi / 3.0)
            canvas.drawCircle(mx + 44 * math.cos(ang), my + 44 * math.sin(ang), 6.0,
                              skia.Paint(Color=skcol(GOLD, 0.9), AntiAlias=True))
        self.tb.draw_line(canvas, "MOTOR", mx, my + 8, "sans", 16, IVORY, align="center", tracking=2.5)

        # Fluxo de partículas animadas Quente -> Motor -> Frio e Trabalho
        for k in range(14):
            ph = (local * 0.55 + k / 14.0) % 1.0
            py = 250 + ph * 138
            px = mx + 12 * math.sin(ph * 6.0 + k)
            canvas.drawCircle(px, py, 5.5, skia.Paint(Color=skcol(ACCENT, 0.88 * (1.0 - 0.3 * ph)), AntiAlias=True))

            # Calor rejeitado para o frio (inevitável)
            py_c = 552 + ph * 138
            px_c = mx + 10 * math.cos(ph * 5.0 + k)
            canvas.drawCircle(px_c, py_c, 4.5, skia.Paint(Color=skcol(COLD, 0.85), AntiAlias=True))

            # Trabalho útil para a direita
            if k % 2 == 0:
                wx = mx + 82 + ph * 340
                canvas.drawCircle(wx, my, 5.0, skia.Paint(Color=skcol(GOLD, 0.95), AntiAlias=True))

        draw_rule(canvas, mx + 86, my, 1210, my, GOLD, width=3.5)
        self.tb.draw_line(canvas, "TRABALHO ÚTIL (W)", 1235, my + 8, "display", 28, GOLD)
        self.tb.draw_block(canvas, "Nem toda a energia se aproveita.\nO rendimento máximo depende apenas das duas temperaturas.",
                           1235, my + 60, "sans", 21, MUTED_LIGHT, 560)
        return True, "Esquema programático · Princípio de Carnot (1824)"

    # ── S12: Clapeyron & Ciclo P-V (108.5..122.0) ──
    def s12_clapeyron(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO III · A FORMA DO CICLO", dark_bg=False)
        local = t - 108.5

        # Esquerda: retrato Clapeyron + figura original de 1837
        draw_plate(canvas, self.assets.get("clapeyron.png", "duotone"), 240, 285, 220, 300)
        draw_label(canvas, self.tb, "Émile Clapeyron (1799–1864)",
                   "Edição inglesa de 1837 (original de 1834)", 380, 175, dark_bg=False, max_width=460)
        draw_plate(canvas, self.assets.get("clapeyron_1837_fig1.png", "duotone"), 480, 620, 640, 360)

        # Direita: Ciclo de Carnot analítico exacto no plano (V, P)
        ox, oy, gw, gh = 1000.0, 200.0, 760.0, 540.0
        draw_rule(canvas, ox, oy, ox, oy + gh, INK, width=2.2, alpha=0.6)
        draw_rule(canvas, ox, oy + gh, ox + gw, oy + gh, INK, width=2.2, alpha=0.6)
        self.tb.draw_line(canvas, "P", ox - 28, oy + 18, "display", 26, INK)
        self.tb.draw_line(canvas, "V", ox + gw + 14, oy + gh + 8, "display", 26, INK)

        # Curvas isotérmicas (P = T/V) e adiabáticas (P V^gamma = const)
        Th, Tc, gamma = 2.60, 1.00, 1.85
        V1, V2 = 0.22, 0.46
        V3 = V2 * (Th / Tc) ** (1.0 / (gamma - 1.0))
        V4 = V1 * (Th / Tc) ** (1.0 / (gamma - 1.0))
        P_max = (Th / V1) * 1.08

        def to_xy(v: float, p: float) -> tuple[float, float]:
            vx = (v - 0.12) / (V3 * 1.04 - 0.12)
            py = p / P_max
            return (ox + vx * gw, oy + (1.0 - py) * gh)

        pts_1 = [to_xy(v, Th / v) for v in np.linspace(V1, V2, 36)]
        c2 = (Th / V2) * (V2 ** gamma)
        pts_2 = [to_xy(v, c2 / (v ** gamma)) for v in np.linspace(V2, V3, 36)]
        pts_3 = [to_xy(v, Tc / v) for v in np.linspace(V3, V4, 36)]
        c4 = (Tc / V4) * (V4 ** gamma)
        pts_4 = [to_xy(v, c4 / (v ** gamma)) for v in np.linspace(V4, V1, 36)]
        all_pts = pts_1 + pts_2 + pts_3 + pts_4

        poly = skia.Path()
        for k, (px, py) in enumerate(all_pts):
            if k == 0:
                poly.moveTo(px, py)
            else:
                poly.lineTo(px, py)
        poly.close()
        canvas.drawPath(poly, skia.Paint(Color=skcol(ACCENT, 0.15), AntiAlias=True))

        # Desenho progressivo e cursor por ramo
        prog = ease(clamp01(local / 3.5))
        n_draw = max(2, int(len(all_pts) * prog))
        seg_cols = [ACCENT, GOLD, COLD, MUTED_DARK]
        for seg_idx in range(4):
            s0 = seg_idx * 36
            s1 = min(n_draw, (seg_idx + 1) * 36 + 1)
            if s1 <= s0 + 1:
                continue
            sp = skia.Path()
            for k in range(s0, s1):
                px, py = all_pts[k % len(all_pts)]
                if k == s0:
                    sp.moveTo(px, py)
                else:
                    sp.lineTo(px, py)
            canvas.drawPath(sp, skia.Paint(Color=skcol(seg_cols[seg_idx], 0.95),
                                           Style=skia.Paint.kStroke_Style, StrokeWidth=5.0, AntiAlias=True))

        phase = prog if local < 3.5 else ((local - 3.5) / 5.5) % 1.0
        cur_x, cur_y = all_pts[int(phase * len(all_pts)) % len(all_pts)]
        canvas.drawCircle(cur_x, cur_y, 9.0, skia.Paint(Color=skcol(ACCENT, 1.0), AntiAlias=True))
        w_cx = sum(p[0] for p in all_pts) / len(all_pts)
        w_cy = sum(p[1] for p in all_pts) / len(all_pts)
        self.tb.draw_line(canvas, "W", w_cx, w_cy + 10,
                          "display", 32, ACCENT, align="center", alpha=0.85)

        # Fantasma "Calórico" que se dissolve aos 116s deixando a estrutura intacta
        if 4.0 < local < 11.5:
            cal_a = ease((local - 4.0) / 1.0) * (1.0 - ease((local - 8.5) / 2.2) if local > 8.5 else 1.0)
            self.tb.draw_line(canvas, "hipótese do calórico", ox + gw * 0.62, oy + 85,
                              "serif_italic", 28, MUTED_DARK, alpha=0.65 * cal_a, align="center")
        if local > 8.0:
            ai = ease((local - 8.0) / 0.8)
            draw_diamond(canvas, 1008, 805, 6.0, ACCENT, alpha=ai)
            self.tb.draw_line(canvas, "A teoria do fluido estava errada; a geometria do limite sobreviveu.",
                              1026, 812, "sans_italic", 22, INK, alpha=ai)
        return False, "Clapeyron: autor desconhecido · Fig. 1 (1837, p. 350): Internet Archive · domínio público"

    # ── S13: Joule (122.0..131.0) ──
    def s13_joule(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO IV · A PRIMEIRA LEI · EQUIVALÊNCIA", dark_bg=False)
        local = t - 122.0
        draw_plate(canvas, self.assets.get("joule2.jpg", "duotone"), 1440, 450, 520, 640)
        draw_label(canvas, self.tb, "James Prescott Joule (1818–1889)",
                   "Equivalente mecânico do calor · 1843, p. 839", 130, 170, dark_bg=False)
        draw_plate(canvas, self.assets.get("joule_1843_p839_equivalent.png", "duotone"),
                   540, 410, 820, 260, highlight=(0.0, 0.20, 1.0, 0.85), hi_alpha=ease(local / 1.4))
        self.tb.draw_line(canvas, "«Entre os dois há sempre uma relação constante.»",
                          130, 595, "serif_italic", 28, INK)

        # Medidor animado Trabalho Mecânico <-> Calor (conservação da energia)
        bal = 0.5 + 0.35 * math.sin(local * 1.6)
        bx, by, bw = 130.0, 680.0, 760.0
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by, bw * bal, 24), 4, 4),
                         skia.Paint(Color=skcol(GOLD, 0.88), AntiAlias=True))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx + bw * bal + 4, by, bw * (1.0 - bal) - 4, 24), 4, 4),
                         skia.Paint(Color=skcol(ACCENT, 0.88), AntiAlias=True))
        self.tb.draw_line(canvas, "TRABALHO MECÂNICO", bx, by + 54, "sans", 14, GOLD, tracking=1.8)
        self.tb.draw_line(canvas, "CALOR", bx + bw, by + 54, "sans", 14, ACCENT, align="right", tracking=1.8)
        self.tb.draw_line(canvas, "SOMA CONSTANTE · CONSERVAÇÃO", bx + bw * 0.5, by - 14,
                          "sans", 13, MUTED_DARK, align="center", tracking=2.0)
        return False, "Retrato: Popular Science Monthly · resumo Joule 1843, p. 839: Internet Archive · domínio público"

    # ── S14: Thomson / Lord Kelvin (131.0..139.0) ──
    def s14_thomson(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO IV · DISSIPAÇÃO DA ENERGIA", dark_bg=False)
        local = t - 131.0
        draw_plate(canvas, self.assets.get("kelvin2.jpg", "duotone"), 1440, 460, 520, 650)
        draw_label(canvas, self.tb, "William Thomson · Lord Kelvin (1824–1907)",
                   "On a Universal Tendency in Nature to the Dissipation of Mechanical Energy, 1852",
                   130, 165, dark_bg=False, max_width=860)
        draw_signature_reveal(canvas, self.assets.get("sig_kelvin.png", "sig_dark"),
                              130, 315, 420, 95, local / 2.2)
        draw_plate(canvas, self.assets.get("thomson_1852_p304.png", "duotone"),
                   570, 610, 880, 340,
                   highlight=(0.04, 0.14, 0.96, 0.44), hi_alpha=ease(local / 1.4))
        return False, "Fotografia: Russell & Sons, 1906 · sem restrições · fac-símile Phil. Mag. 4 (1852), p. 304 · domínio público"

    # ── S15: Clausius & Entropia (139.0..158.0) ──
    def s15_clausius(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        local = t - 139.0
        if local < 5.8:
            self.bg_paper(canvas, t)
            self.top_tag(canvas, "ATO IV · RUDOLF CLAUSIUS · 1865", dark_bg=False)
            draw_plate(canvas, self.assets.get("clausius.jpg", "duotone"), 1390, 460, 560, 680)
            draw_label(canvas, self.tb, "Rudolf Clausius (1822–1888)",
                       "Em 1865 cunhou a palavra «entropia» (do grego trope, transformação).",
                       140, 310, dark_bg=False, max_width=760)
            draw_signature_reveal(canvas, self.assets.get("sig_clausius.png", "sig_dark"),
                                  140, 495, 460, 125, local / 2.4)
            return False, "AIP Emilio Segrè Visual Archives, Lande Collection · CC0"
        else:
            self.bg_paper(canvas, t, vignette=0.07)
            self.top_tag(canvas, "ATO IV · A SEGUNDA LEI", dark_bg=False)
            sub_t = local - 5.8
            draw_plate(canvas, self.assets.get("clausius_quote.png", "duotone"),
                       W * 0.5, 310, 1380, 360,
                       crop=(0.495, 0.797, 0.985, 0.960),
                       highlight=(0.0, 0.48, 1.0, 1.0), hi_alpha=ease(sub_t / 1.5))
            self.tb.draw_block(
                canvas,
                "«A energia do mundo é constante.\nA entropia do mundo tende para um máximo.»",
                W * 0.5, 575, "serif_italic", 42, INK, 1360, align="center", line_height=1.32,
            )
            self.tb.draw_line(canvas, "Rudolf Clausius, Annalen der Physik, 1865, p. 400 · tradução própria",
                              W * 0.5, 685, "sans", 16, MUTED_DARK, align="center")
            if sub_t > 6.5:
                aa = ease((sub_t - 6.5) / 1.8)
                x0, x1 = 360.0, 360.0 + 1200.0 * aa
                draw_rule(canvas, x0, 775, x1, 775, ACCENT, width=4.5)
                if aa > 0.92:
                    p = skia.Path()
                    p.moveTo(x1 + 14, 775)
                    p.lineTo(x1 - 8, 764)
                    p.lineTo(x1 - 8, 786)
                    p.close()
                    canvas.drawPath(p, skia.Paint(Color=skcol(ACCENT, 1.0), AntiAlias=True))
                draw_diamond(canvas, 775, 818, 6.0, ACCENT, alpha=aa)
                self.tb.draw_line(canvas, "o sentido do tempo", 796, 827,
                                  "sans_italic", 30, INK, alpha=aa)
            return False, "Clausius, 1865, p. 400 · domínio público"

    # ── S16: Simulação Real 2D de Gás Elástico & Contagem de Microestados (158.0..173.5) ──
    def s16_gas2d(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_heat(canvas, t, intensity=0.35)
        self.top_tag(canvas, "ATO V · A INTERPRETAÇÃO ESTATÍSTICA", dark_bg=True)
        local = t - 158.0
        f_idx = min(len(self.gas["pos"]) - 1, max(0, int(local * 25)))
        pos = self.gas["pos"][f_idx]
        spd = self.gas["spd"][f_idx]
        half = self.gas["half"]

        # Caixa de simulação à esquerda
        bx, by, bw, bh = 120.0, 140.0, 960.0, 680.0
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by, bw, bh), 12, 12),
                         skia.Paint(Color=skcol((18, 22, 30), 0.92), AntiAlias=True))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by, bw, bh), 12, 12),
                         skia.Paint(Color=skcol(MUTED_LIGHT, 0.35), Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True))

        # Divisória central que abre a t_local = 2.8s
        if local < 3.4:
            wall_open = ease(clamp01((local - 2.8) / 0.6))
            y_top = by + wall_open * (bh * 0.5)
            y_bot = by + bh - wall_open * (bh * 0.5)
            if y_top < by + bh * 0.49:
                draw_rule(canvas, bx + bw * 0.5, by, bx + bw * 0.5, by + bh * 0.5 * (1.0 - wall_open),
                          GOLD, width=3.0, alpha=1.0 - wall_open)
                draw_rule(canvas, bx + bw * 0.5, by + bh * (0.5 + 0.5 * wall_open), bx + bw * 0.5, by + bh,
                          GOLD, width=3.0, alpha=1.0 - wall_open)

        # Partículas com glow suave colorido por energia/velocidade
        for i in range(len(pos)):
            px = bx + float(pos[i, 0]) * bw
            py = by + float(pos[i, 1]) * bh
            v_norm = clamp01((float(spd[i]) - 0.12) / 0.55)
            col = (
                int(COLD[0] + (ACCENT[0] - COLD[0]) * v_norm),
                int(COLD[1] + (ACCENT[1] - COLD[1]) * v_norm),
                int(COLD[2] + (ACCENT[2] - COLD[2]) * v_norm),
            )
            canvas.drawCircle(px, py, 9.0, skia.Paint(Color=skcol(col, 0.22), AntiAlias=True))
            canvas.drawCircle(px, py, 5.2, skia.Paint(Color=skcol(col, 0.95), AntiAlias=True))

        # Rótulos das câmaras e eixos
        self.draw_with_sub(canvas, "CÂMARA QUENTE · T", "H", "", bx + 16, by - 16, "sans", 14, ACCENT, tracking=1.6)
        self.draw_with_sub(canvas, "CÂMARA FRIA · T", "C", "", bx + bw - 190, by - 16, "sans", 14, COLD, tracking=1.6)

        # Painel direito: Curva em tempo real da entropia de mistura S(t)
        gx, gy, gw, gh = 1170.0, 260.0, 620.0, 320.0
        self.tb.draw_line(canvas, "PROBABILIDADE DE CONFIGURAÇÃO", gx, 190, "sans", 15, GOLD, tracking=2.2)
        self.tb.draw_line(canvas, "A mistura não se desfaz", gx, 232, "display", 34, IVORY)
        draw_rule(canvas, gx, gy, gx, gy + gh, MUTED_LIGHT, width=1.8, alpha=0.5)
        draw_rule(canvas, gx, gy + gh, gx + gw, gy + gh, MUTED_LIGHT, width=1.8, alpha=0.5)
        self.tb.draw_line(canvas, "S(t)", gx - 42, gy + 18, "sans_italic", 18, MUTED_LIGHT)
        self.tb.draw_line(canvas, "tempo", gx + gw - 52, gy + gh + 26, "sans", 15, MUTED_LIGHT)

        ent_series = self.gas["entropy"][: f_idx + 1]
        if len(ent_series) > 1:
            ep = skia.Path()
            n_tot = len(self.gas["entropy"])
            for k, val in enumerate(ent_series):
                ex = gx + (k / max(1, n_tot - 1)) * gw
                ey = gy + gh - float(val) * gh * 0.92
                if k == 0:
                    ep.moveTo(ex, ey)
                else:
                    ep.lineTo(ex, ey)
            canvas.drawPath(ep, skia.Paint(Color=skcol(ACCENT, 0.95), Style=skia.Paint.kStroke_Style,
                                           StrokeWidth=3.5, AntiAlias=True))
            lx = gx + (f_idx / max(1, n_tot - 1)) * gw
            ly = gy + gh - float(ent_series[-1]) * gh * 0.92
            canvas.drawCircle(lx, ly, 7.0, skia.Paint(Color=skcol(ACCENT, 1.0), AntiAlias=True))

        self.tb.draw_block(canvas, "Há esmagadoramente mais microestados misturados do que separados. A irreversibilidade é estatística.",
                           gx, 650, "sans", 22, MUTED_LIGHT, 620, line_height=1.35)
        return True, "Simulação elástica 2D (240 partículas · colisões exactas)"

    # ── S17: Boltzmann S = k log W (173.5..182.0) ──
    def s17_boltzmann(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_paper(canvas, t)
        self.top_tag(canvas, "ATO V · LUDWIG BOLTZMANN · CONTAGEM", dark_bg=False)
        local = t - 173.5
        draw_plate(canvas, self.assets.get("boltzmann4.jpg", "duotone"), 1430, 440, 500, 620)
        draw_label(canvas, self.tb, "Ludwig Boltzmann (1844–1906)",
                   "A entropia mede o número de microestados compatíveis com o estado macroscópico.",
                   130, 165, dark_bg=False, max_width=860)
        draw_plate(canvas, self.assets.get("boltzmann_1896_p115_wahrscheinlichkeit.png", "duotone"),
                   540, 435, 820, 210, highlight=(0.0, 0.45, 1.0, 0.95), hi_alpha=ease(local / 1.5))
        self.tb.draw_line(canvas, "«Esta fórmula é agora obtida por simples contagem.» (1896, p. 115)",
                          130, 585, "serif_italic", 25, INK)

        draw_rule(canvas, 130, 655, 175, 655, ACCENT, width=3.5)
        self.tb.draw_line(canvas, "S = k log W", 130, 735, "display", 72, INK)
        self.tb.draw_line(canvas, "FÓRMULA NA LÁPIDE · NOTAÇÃO CONSAGRADA POR PLANCK",
                          132, 775, "sans", 15, MUTED_DARK, tracking=2.0)
        return False, "Foto 1902: autor anónimo (PD-US) · Vorlesungen über Gastheorie, 1896, p. 115: Internet Archive · domínio público"

    # ── S18: Morte Térmica / Extrapolação Cósmica (182.0..192.0) ──
    def s18_heatdeath(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_cosmos(canvas, t, cool=0.35 + 0.65 * u)
        local = t - 182.0
        # Dissolve cinematográfico full-bleed: Sol -> Radiação Cósmica -> Campo Profundo
        if local < 4.0:
            a1 = (1.0 - ease((local - 2.8) / 1.2) if local > 2.8 else 1.0) * 0.72
            draw_cover(canvas, self.assets.get("solar.jpg"), (0, 0, W, H),
                       zoom=1.02 + 0.08 * (local / 4.0), alpha=a1, darken=0.25)
        if 2.4 < local < 7.2:
            a2 = ease((local - 2.4) / 1.1) * (1.0 - ease((local - 5.8) / 1.4) if local > 5.8 else 1.0) * 0.65
            draw_cover(canvas, self.assets.get("cmb.jpg"), (0, 0, W, H),
                       zoom=1.06 - 0.05 * clamp01((local - 2.4) / 4.8), alpha=a2, darken=0.30)
        if local > 5.4:
            a3 = ease((local - 5.4) / 1.3) * 0.68
            draw_cover(canvas, self.assets.get("deepfield.jpg"), (0, 0, W, H),
                       zoom=1.0 + 0.10 * clamp01((local - 5.4) / 4.6), alpha=a3, darken=0.32)

        self.top_tag(canvas, "ATO V · ESCALA CÓSMICA", dark_bg=True)
        # Anel de arrefecimento 2,7 K
        cx, cy = W * 0.5, 450.0
        for r_ring, al in ((210, 0.28), (310, 0.16)):
            canvas.drawCircle(cx, cy, r_ring, skia.Paint(Color=skcol(COLD, al),
                              Style=skia.Paint.kStroke_Style, StrokeWidth=1.5, AntiAlias=True))
        phase_txt = ("Estrelas · gradientes activos" if local < 3.4 else
                     ("Radiação cósmica de fundo · 2,7 K" if local < 6.8 else "Universo profundo"))
        self.tb.draw_line(canvas, phase_txt, cx, 460, "display", 38, IVORY, align="center", shadow=True)

        ae = ease(clamp01((local - 1.5) / 1.0))
        draw_diamond(canvas, 250, 742, 6.5, ACCENT, alpha=ae)
        self.tb.draw_line(canvas, "Se o universo for um sistema isolado, caminha para o equilíbrio térmico (extrapolação cosmológica).",
                          272, 750, "sans_italic", 24, IVORY, alpha=ae, shadow=True)
        return True, "NASA / WMAP Science Team · ESA Hubble · domínio público"

    # ── S19: Três Propriedades (192.0..203.5) ──
    def s19_recap3(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_lattice(canvas, t, fade=0.35)
        self.top_tag(canvas, "ATO VI · TRÊS LIÇÕES DA TERMODINÂMICA", dark_bg=True)
        local = t - 192.0
        cards = [
            ("01", "Perda inevitável", "Nenhuma máquina real devolve tudo o que recebe.", 0.0),
            ("02", "Limite universal", "O tecto não escolhe material nem engenho.", 2.8),
            ("03", "Da máquina à lei", "O princípio nasceu de observar máquinas reais.", 5.6),
        ]
        for idx, (num, title, desc, t0) in enumerate(cards):
            a = ease(clamp01((local - t0) / 0.8))
            cx = 160 + idx * 560
            cy = 240
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx, cy, 480, 460), 14, 14),
                             skia.Paint(Color=skcol((22, 26, 36), 0.78 * a), AntiAlias=True))
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx, cy, 480, 460), 14, 14),
                             skia.Paint(Color=skcol(GOLD if idx == 1 else COLD, 0.38 * a),
                                        Style=skia.Paint.kStroke_Style, StrokeWidth=1.8, AntiAlias=True))
            self.tb.draw_line(canvas, num, cx + 36, cy + 70, "display", 22, ACCENT, alpha=a, tracking=2.0)
            # Ícone geométrico animado por cartão
            ix, iy = cx + 240, cy + 195
            if idx == 0:
                canvas.drawCircle(ix, iy, 54, skia.Paint(Color=skcol(ACCENT, 0.85 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=3.0))
                draw_rule(canvas, ix - 38, iy, ix + 38, iy, GOLD, width=3.0, alpha=a)
                draw_rule(canvas, ix, iy, ix, iy + 54, COLD, width=3.0, alpha=a)
            elif idx == 1:
                canvas.drawArc(skia.Rect.MakeXYWH(ix - 54, iy - 54, 108, 108), 0, 360 * a, False,
                               skia.Paint(Color=skcol(GOLD, 0.9 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=3.5))
                canvas.drawCircle(ix + 54 * math.cos(t * 1.8), iy + 54 * math.sin(t * 1.8), 7,
                                  skia.Paint(Color=skcol(ACCENT, a)))
            else:
                draw_rule(canvas, ix - 60, iy + 25, ix + 60, iy - 25, COLD, width=3.0, alpha=a)
                canvas.drawRect(skia.Rect.MakeXYWH(ix - 52, iy - 20, 36, 36),
                                skia.Paint(Color=skcol(GOLD, 0.75 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5))
                canvas.drawCircle(ix + 38, iy - 12, 16, skia.Paint(Color=skcol(ACCENT, 0.85 * a)))

            self.tb.draw_line(canvas, title, cx + 36, cy + 320, "display", 32, IVORY, alpha=a)
            self.tb.draw_block(canvas, desc, cx + 36, cy + 365, "sans", 21, MUTED_LIGHT, 408, alpha=a)
        return True, ""

    # ── S20: Landauer 1961 — Poço Duplo & Apagamento de Bit (203.5..215.0) ──
    def s20_landauer(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_lattice(canvas, t, fade=0.65)
        self.top_tag(canvas, "ATO VI · INFORMAÇÃO E CALOR", dark_bg=True)
        local = t - 203.5

        # Curva de potencial duplo poço animada (ciclo de apagamento 0/1 -> 0)
        ox, oy, pw, ph = 200.0, 260.0, 740.0, 360.0
        cyc = (local / 3.8) % 1.0
        tilt = math.sin(clamp01((cyc - 0.15) / 0.55) * math.pi)
        barrier = 1.0 - 0.82 * math.sin(clamp01((cyc - 0.10) / 0.50) * math.pi)

        curve = skia.Path()
        for k in range(121):
            x_n = -1.35 + (k / 120.0) * 2.70
            v = barrier * (x_n ** 4 - 2.0 * x_n ** 2 + 1.0) - tilt * 0.55 * (-x_n)
            px = ox + (k / 120.0) * pw
            py = oy + ph - clamp01(v / 2.2) * ph
            if k == 0:
                curve.moveTo(px, py)
            else:
                curve.lineTo(px, py)
        canvas.drawPath(curve, skia.Paint(Color=skcol(COLD, 0.90), Style=skia.Paint.kStroke_Style,
                                          StrokeWidth=3.5, AntiAlias=True))

        # Partículas de bit (estado 1 move-se irreversivelmente para 0)
        b0_x = ox + pw * (0.28 + 0.04 * math.sin(local * 3.0))
        b1_prog = ease(clamp01((cyc - 0.25) / 0.45))
        b1_x = ox + pw * (0.72 * (1.0 - b1_prog) + 0.28 * b1_prog)
        for bx in (b0_x, b1_x):
            canvas.drawCircle(bx, oy + ph - 55, 13.0, skia.Paint(Color=skcol(ACCENT, 0.95), AntiAlias=True))
        self.tb.draw_line(canvas, "0", ox + pw * 0.28, oy + ph + 45, "display", 28, IVORY, align="center")
        self.tb.draw_line(canvas, "1", ox + pw * 0.72, oy + ph + 45, "display", 28, MUTED_LIGHT, align="center")

        # Onda térmica emitida no momento do apagamento
        if 0.55 < cyc < 0.95:
            rp = (cyc - 0.55) / 0.40
            canvas.drawCircle(ox + pw * 0.28, oy + ph - 55, 20.0 + rp * 220.0,
                              skia.Paint(Color=skcol(ACCENT, (1.0 - rp) * 0.65),
                                         Style=skia.Paint.kStroke_Style, StrokeWidth=3.0, AntiAlias=True))

        # Direita: Fórmula e nota rigorosa
        rx = 1040.0
        draw_rule(canvas, rx, 260, rx + 42, 260, ACCENT, width=3.5)
        self.tb.draw_line(canvas, "PRINCÍPIO DE LANDAUER (1961)", rx, 310, "sans", 15, GOLD, tracking=2.4)
        self.draw_with_sub(canvas, "Q ≥ k", "B", "T ln 2", rx, 405, "display", 74, IVORY)
        self.tb.draw_block(canvas, "Apagar 1 bit de informação numa operação logicamente irreversível dissipa energia mínima (~2,9 × 10⁻²¹ J a 300 K).",
                           rx, 460, "sans", 23, MUTED_LIGHT, 740, line_height=1.35)
        self.tb.draw_line(canvas, "Os computadores reais dissipam ordens de grandeza acima deste limite.",
                          rx, 585, "sans_italic", 20, COLD)
        return True, "R. Landauer, IBM J. Res. Dev. 5 (1961), 183–191 · DOI 10.1147/rd.53.0183"

    # ── S21: Perguntas em Aberto sobre IA & Informação (215.0..227.5) ──
    def s21_questions(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        self.bg_lattice(canvas, t, fade=1.0)
        self.top_tag(canvas, "ATO VI · MÁQUINAS QUE PENSAM · EM ABERTO", dark_bg=True)
        local = t - 215.0
        if local < 5.6:
            a = ease(min(1.0, local / 0.7))
            draw_diamond(canvas, 180, 392, 9.0, ACCENT, alpha=a)
            self.tb.draw_block(canvas, "Haverá um limite universal\npara neurónios e silício?",
                               215, 415, "serif_italic", 72, IVORY, 1450, alpha=a, line_height=1.24)
            self.tb.draw_line(canvas, "Analogia aberta — sem resposta definitiva.",
                              215, 630, "sans", 20, MUTED_LIGHT, alpha=0.8 * a)
        else:
            a = ease(min(1.0, (local - 5.6) / 0.7))
            draw_diamond(canvas, 180, 372, 9.0, ACCENT, alpha=a)
            self.tb.draw_block(canvas, "E se informação e física forem\nduas faces da mesma realidade?",
                               215, 395, "serif_italic", 68, IVORY, 1480, alpha=a, line_height=1.24)
            self.tb.draw_block(
                canvas,
                "Shannon 1948 · Jaynes 1957 · Wheeler 1990 («it from bit»)\n"
                "◇ Vopson 2022–23 («segunda lei da infodinâmica»): hipótese contestada, sem consenso.",
                215, 625, "sans", 19, MUTED_LIGHT, 1400, alpha=0.88 * a, line_height=1.42,
            )
        return True, "Referências verificadas em QA.md"

    # ── S22: Fecho em Aberto (227.5..240.0) ──
    def s22_closing(self, canvas: skia.Canvas, t: float, u: float, dur: float) -> tuple[bool, str]:
        local = t - 227.5
        fade_bg = 1.0 - 0.75 * ease(clamp01((local - 6.0) / 5.0))
        self.bg_lattice(canvas, t, fade=fade_bg)
        if local < 6.2:
            a = ease(min(1.0, local / 0.8)) * (1.0 - ease((local - 5.3) / 0.9) if local > 5.3 else 1.0)
            draw_diamond(canvas, 180, 412, 9.0, ACCENT, alpha=a)
            self.tb.draw_block(canvas, "Talvez o universo, ao evoluir,\nseja o modo de se conhecer.",
                               215, 435, "serif_italic", 68, IVORY, 1450, alpha=a, line_height=1.25)
        else:
            sub = local - 6.2
            a = ease(min(1.0, sub / 0.9))
            draw_rule(canvas, W * 0.5 - 32, 375, W * 0.5 + 32, 375, ACCENT, width=3.5, alpha=a)
            self.tb.draw_block(canvas, "Falta o Carnot\nda máquina que pensa.",
                               W * 0.5, 455, "display", 82, IVORY, 1500, alpha=a, align="center", line_height=1.18)
            self.tb.draw_line(canvas, "Um modelo abstracto dos limites — e das possibilidades — do pensamento.",
                              W * 0.5, 645, "serif_italic", 30, MUTED_LIGHT, alpha=0.92 * a, align="center")
            fade_end = clamp01((dur - local) / 1.4)
            if fade_end < 1.0:
                canvas.drawRect(skia.Rect.MakeWH(W, H),
                                skia.Paint(Color=skcol(OBSIDIAN, 1.0 - fade_end)))
        return True, "TermoLLM · Inércia 2026 / FCUL-LEBB · CC BY-SA 4.0"

    def render_scene(self, canvas: skia.Canvas, scene: dict, t: float) -> tuple[bool, str]:
        dur = scene["end"] - scene["start"]
        u = clamp01((t - scene["start"]) / max(0.001, dur))
        fn = getattr(self, scene["id"].lower())
        return fn(canvas, t, u, dur)
