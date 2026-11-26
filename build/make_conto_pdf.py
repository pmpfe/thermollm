#!/usr/bin/env python3
"""Compõe deliver/uc/CONTO.pdf a partir de deliver/uc/CONTO.md.

A4, EB Garamond, texto justificado, cabeçalho de secção e numeração de
página. Sem dependências além de reportlab e das fontes em build/fonts/.
As variantes SemiBold são instâncias estáticas da EB Garamond variável.

Uso: python3 build/make_conto_pdf.py
"""

import html
import re
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph
from reportlab.platypus.flowables import HRFlowable

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "deliver" / "uc" / "CONTO.md"
OUT = ROOT / "deliver" / "uc" / "CONTO.pdf"
FONTS = ROOT / "build" / "fonts"

INK = HexColor("#241C14")
SEPIA = HexColor("#6B4A2F")
ACCENT = HexColor("#9C3B2E")
RULE = HexColor("#C9B99C")

TITLE = "A seta do tempo"
SUBTITLE = "notas sobre o limite das máquinas"
KICKER = "TERMODINÂMICA E TEORIA CINÉTICA  ·  FCUL / LEBB"
RUNNING = "A seta do tempo — notas de apoio"

PAGE_W, PAGE_H = A4
MARGIN_L = MARGIN_R = 27 * mm
MARGIN_T = 28 * mm
MARGIN_B = 26 * mm


def register_fonts():
    pdfmetrics.registerFont(TTFont("Garamond", FONTS / "EBGaramond.ttf"))
    pdfmetrics.registerFont(TTFont("Garamond-It", FONTS / "EBGaramond-Italic.ttf"))
    pdfmetrics.registerFont(TTFont("Garamond-Sb", FONTS / "EBGaramond-SemiBold.ttf"))
    pdfmetrics.registerFont(TTFont("Garamond-SbIt", FONTS / "EBGaramond-SemiBoldItalic.ttf"))
    pdfmetrics.registerFont(TTFont("Inter", FONTS / "Inter.ttf"))
    pdfmetrics.registerFont(TTFont("Inter-It", FONTS / "Inter-Italic.ttf"))
    pdfmetrics.registerFontFamily(
        "Garamond", normal="Garamond", bold="Garamond-Sb",
        italic="Garamond-It", boldItalic="Garamond-SbIt",
    )
    pdfmetrics.registerFontFamily(
        "Inter", normal="Inter", bold="Inter", italic="Inter-It", boldItalic="Inter-It",
    )


def inline(text):
    """Markdown mínimo → marcação de Paragraph."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r'<font name="Inter" size="9.2">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    return text


def parse(md):
    """Devolve [(kind, payload)] com kind em title/section/para/note."""
    blocks = []
    buf = []

    def flush():
        if buf:
            blocks.append(("para", " ".join(buf).strip()))
            buf.clear()

    for raw in md.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith("## "):
            flush()
            blocks.append(("section", line[3:].strip()))
        elif line.startswith("# "):
            flush()
            blocks.append(("title", line[2:].strip()))
        else:
            buf.append(line)
    flush()
    return blocks


def styles():
    s = {}
    s["kicker"] = ParagraphStyle(
        "kicker", fontName="Inter", fontSize=7.2, leading=11,
        textColor=SEPIA, spaceAfter=10 * mm,
    )
    s["title"] = ParagraphStyle(
        "title", fontName="Garamond", fontSize=31, leading=34,
        textColor=INK, spaceAfter=2 * mm,
    )
    s["subtitle"] = ParagraphStyle(
        "subtitle", fontName="Garamond-It", fontSize=15.5, leading=19,
        textColor=SEPIA, spaceAfter=9 * mm,
    )
    s["section"] = ParagraphStyle(
        "section", fontName="Inter", fontSize=8.4, leading=12,
        textColor=ACCENT, spaceBefore=9 * mm, spaceAfter=2.6 * mm,
    )
    s["para"] = ParagraphStyle(
        "para", fontName="Garamond", fontSize=11.6, leading=17.2,
        textColor=INK, alignment=TA_LEFT, firstLineIndent=5.5 * mm,
        spaceAfter=2.2 * mm,
    )
    s["para_first"] = ParagraphStyle("para_first", parent=s["para"], firstLineIndent=0)
    s["note"] = ParagraphStyle(
        "note", fontName="Garamond-It", fontSize=9.8, leading=14,
        textColor=SEPIA, alignment=TA_LEFT, spaceBefore=3 * mm,
    )
    return s


def draw_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.5)
    y = MARGIN_B - 6 * mm
    canvas.line(MARGIN_L, y, PAGE_W - MARGIN_R, y)
    canvas.setFont("Inter", 6.8)
    canvas.setFillColor(SEPIA)
    canvas.drawString(MARGIN_L, y - 5.2 * mm, RUNNING)
    canvas.drawRightString(PAGE_W - MARGIN_R, y - 5.2 * mm, str(canvas.getPageNumber()))
    canvas.restoreState()


def build():
    register_fonts()
    st = styles()
    blocks = parse(SRC.read_text(encoding="utf-8"))

    story = []
    first_para = True
    for i, (kind, payload) in enumerate(blocks):
        if kind == "title":
            head, _, tail = payload.partition(" — ")
            story.append(Paragraph(KICKER, st["kicker"]))
            story.append(Paragraph(inline(head), st["title"]))
            story.append(Paragraph(inline(tail or SUBTITLE), st["subtitle"]))
            story.append(HRFlowable(
                width="100%", thickness=0.6, color=RULE,
                spaceBefore=0, spaceAfter=2 * mm,
            ))
            first_para = True
        elif kind == "section":
            story.append(Paragraph(inline(payload.upper()), st["section"]))
            first_para = True
        else:
            style = st["para_first"] if first_para else st["para"]
            story.append(Paragraph(inline(payload), style))
            first_para = False
    # Nota final em corpo menor
    last = story[-1]
    if isinstance(last, Paragraph) and last.text.startswith("<i>Fontes completas"):
        story[-1] = Paragraph(last.text, st["note"])

    doc = BaseDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=MARGIN_L, rightMargin=MARGIN_R,
        topMargin=MARGIN_T, bottomMargin=MARGIN_B,
        title=f"{TITLE} — {SUBTITLE}", author="",
        subject="Texto de apoio · Termodinâmica e Teoria Cinética (FCUL/LEBB)",
        creator="build/make_conto_pdf.py",
    )
    frame = Frame(
        MARGIN_L, MARGIN_B, PAGE_W - MARGIN_L - MARGIN_R,
        PAGE_H - MARGIN_T - MARGIN_B, id="body",
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=draw_page)])
    doc.build(story)
    print(f"{OUT.relative_to(ROOT)}  ({OUT.stat().st_size / 1024:.0f} kB)")


if __name__ == "__main__":
    build()
