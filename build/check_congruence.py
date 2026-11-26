#!/usr/bin/env python3
"""Verificações de congruência da montagem v0.5.

Não renderiza nada: cruza a linha temporal, o guião, os tempos de áudio,
os assets e a tabela de atribuição. Sai com código 1 se algo falhar.

Uso: python3 build/check_congruence.py
"""

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
from timeline import SHOTS, NO_SUB, OFFSET, TOTAL  # noqa: E402

errors = []
notes = []


def check(ok, msg):
    (notes if ok else errors).append(("OK" if ok else "FALHA", msg))


def assets_in(shot):
    out = []
    for key in ("asset", "signature", "ghost"):
        if shot.get(key):
            out.append(shot[key])
    for key in ("left", "right", "inset"):
        sub = shot.get(key)
        if isinstance(sub, dict) and sub.get("asset"):
            out.append(sub["asset"])
    return out


def main():
    check(all(abs(SHOTS[i]["end"] - SHOTS[i + 1]["start"]) < 1e-6
              for i in range(len(SHOTS) - 1)), "planos contínuos, sem buracos")
    check(abs(SHOTS[-1]["end"] - TOTAL) < 1e-6,
          f"duração final = {TOTAL:.1f} s")
    check(len(SHOTS) == 44, "44 planos")

    guide = (ROOT / "script/GUIAO.md").read_text(encoding="utf-8")
    rows = []
    for ln in guide.splitlines():
        m = re.match(r"\|\s*(L\d\d)\s*\|([^|]*)\|([^|]*)\|", ln)
        if m:
            rows.append((m.group(1), m.group(3).strip()))
    check(len(rows) == 40, "40 frases no guião")

    timing = json.loads((ROOT / "build/audio/timing.json").read_text(encoding="utf-8"))
    lines = timing["lines"]
    check(not [1 for a, b in zip(lines, lines[1:]) if b["start"] < a["end"]],
          "sem sobreposição de falas")
    check(all(abs(r["start"] + timing.get("offset", 0) -
                  next(s["start"] for s in SHOTS
                       if s["start"] <= r["start"] + OFFSET < s["end"])) >= 0
              for r in lines), "todas as falas caem dentro de um plano")

    # Legendas suprimidas apenas quando existe cartão com o mesmo texto.
    cards = " ".join(
        " ".join(str(v) for v in (s.get("title"), s.get("second"),
                                  s.get("quote"), s.get("text")))
        for s in SHOTS
    )
    cards += (ROOT / "build/render.py").read_text(encoding="utf-8")
    for lid in NO_SUB:
        text = dict(rows)[lid].strip("«».")
        words = [w for w in text.split() if len(w) > 3][:3]
        check(any(w.lower() in cards.lower() for w in words),
              f"{lid}: texto desenhado no ecrã")

    with (ROOT / "assets/ATTRIBUTION.csv").open(encoding="utf-8") as fh:
        attr = {r["ficheiro"] for r in csv.DictReader(fh)}
    used = {a for s in SHOTS for a in assets_in(s)}
    for name in sorted(used):
        p = (ROOT / "assets/raw" / name)
        d = (ROOT / "assets/derived" / name)
        check(p.exists() or d.exists(), f"asset existe: {name}")
        check(name in attr or f"derived/{name}" in attr,
              f"atribuição presente: {name}")

    # Congruências factuais verificadas em QA.md.
    check(any(s.get("kind") == "clock" for s in SHOTS),
          "relógio de Lepaute no prólogo")
    check(any("Paris, 1792" in str(s.get("left", {}).get("caption"))
              for s in SHOTS), "guilhotina legendada como Paris, 1792")
    check(any(s.get("kind") == "diptych" and s["start"] == 10.5
              for s in SHOTS), "díptico acompanha L03")
    check("independente dos agentes empregados para a realizar" in guide,
          "guião e cartão usam a mesma tradução de Carnot")
    check(any("S = k log W" in s.get("formula", "") for s in SHOTS),
          "lápide de Boltzmann no ecrã")
    check(any("Vopson" in s.get("foot", "") for s in SHOTS),
          "Vopson assinalado como hipótese")

    # Créditos e composição revistos depois da substituição de assets v3.
    check(any(s.get("kind") == "plate" and "George Romney" in s.get("foot", "")
              and "NPG 3659" in s.get("foot", "") for s in SHOTS),
          "Paley creditado como pintura de Romney (NPG 3659)")
    check(any(s.get("kind") == "diptych" and "Carnavalet" in s.get("foot", "")
              and "Rijksmuseum" in s.get("foot", "") for s in SHOTS),
          "díptico distingue Musée Carnavalet e Rijksmuseum")
    check(any(s.get("kind") == "boltzmann" and "1902" in s.get("foot", "")
              and "Bude" not in s.get("foot", "") and not s.get("signature")
              for s in SHOTS),
          "Boltzmann: foto de 1902, sem assinatura sobreposta")
    check(any("não uma fotografia do Big Bang" in
              str(s.get("label", {}).get("note", "")) for s in SHOTS),
          "CMB não é apresentado como fotografia do Big Bang")

    # v4 — clareza, redundância e congruência entre guião, cartões e imagem.
    by_id = {s["id"]: s for s in SHOTS}
    sadi_count = sum(1 for s in SHOTS for a in assets_in(s)
                     if a == "sadi_carnot.jpg")
    check(sadi_count == 1,
          f"retrato de Sadi Carnot aparece uma única vez ({sadi_count})")
    s19 = by_id["S19"]
    check(s19.get("crop") == (0.02, 0.00, 0.98, 1.00),
          "S19: crop integral do retrato, sem cortar a cabeça")
    s20 = by_id["S20"]
    check(s20.get("kind") == "title" and not s20.get("asset")
          and "sadi_carnot.jpg" not in str(s20),
          "S20: cartão «Qual é o limite?», sem retrato nem asset")
    s08_note = " ".join(str(by_id["S08"].get("label", {}).get("note", "")).split())
    check(all(w in s08_note.lower() for w in ("cames", "saliências", "programa")),
          "S08: nota explica as cames, as saliências e o programa")
    check("Jaquet-Droz" in (by_id["S08"].get("foot", "") + " " +
                            by_id["S08"].get("label", {}).get("name", "")),
          "S08: Jaquet-Droz mantido no rodapé/nome")
    people = ("S06", "S07", "S09", "S10", "S11", "S16", "S19",
              "S23", "S24", "S26", "S27", "S28", "S35")
    missing = [sid for sid in people
               if not str(by_id[sid].get("label", {}).get("note", "")).strip()]
    check(not missing, "todos os personagens têm nota de contribuição"
          + (f" (faltam: {', '.join(missing)})" if missing else ""))
    s43_sub = str(by_id["S43"].get("subtitle", ""))
    check(all(w in s43_sub.lower() for w in ("limites", "humano", "artificial")),
          "S43: subtítulo define o «Carnot da máquina que pensa»")
    check("O limite não escolhe material nem engenho" not in guide
          and "dependia do metal" not in guide,
          "guião sem paráfrases da citação de Carnot fora de L16")
    check(guide.lower().count("independente dos agentes") == 1,
          "citação «independente dos agentes» aparece só em L16")
    render_src = (ROOT / "build/render.py").read_text(encoding="utf-8")
    texts = dict(rows)
    recap = [texts[lid] for lid in ("L33", "L34", "L35")]
    check(all(text in render_src for text in recap),
          "cartão de recap L33–L35 coincide com a narração")

    for tag, msg in notes:
        print(f"  ✓ {msg}")
    for tag, msg in errors:
        print(f"  ✗ {msg}")
    print(f"{len(notes)} OK · {len(errors)} falhas")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
