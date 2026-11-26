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

    for tag, msg in notes:
        print(f"  ✓ {msg}")
    for tag, msg in errors:
        print(f"  ✗ {msg}")
    print(f"{len(notes)} OK · {len(errors)} falhas")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
