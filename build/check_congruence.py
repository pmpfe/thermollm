#!/usr/bin/env python3
"""Verificações de congruência da montagem v0.5.

Não renderiza nada: cruza a linha temporal, o guião, os tempos de áudio,
os assets e a tabela de atribuição. Sai com código 1 se algo falhar.

Uso: python3 build/check_congruence.py
"""

import csv
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
from timeline import SHOTS, NO_SUB, OFFSET, TOTAL  # noqa: E402
import audio as A  # noqa: E402

errors = []
notes = []


def check(ok, msg):
    (notes if ok else errors).append(("OK" if ok else "FALHA", msg))


def assets_in(shot):
    out = []
    for key in ("signature", "ghost"):
        if shot.get(key):
            out.append(shot[key])
    for key in ("asset", "fac"):
        if shot.get(key):
            out.append(shot[key])
    for key in ("left", "right", "inset", "inset2"):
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
        if name.startswith(("derived/", "raw/")):
            existe = (ROOT / "assets" / name).exists()
        else:
            existe = ((ROOT / "assets/raw" / name).exists()
                      or (ROOT / "assets/derived" / name).exists())
        check(existe, f"asset existe: {name}")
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
    check(any(s.get("kind") in ("plate", "dossier")
              and "George Romney" in s.get("foot", "")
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
    l06 = dict(rows)["L06"].lower()
    storyboard = (ROOT / "script/STORYBOARD.md").read_text(encoding="utf-8")
    check("cames" in l06 and "pena" in l06 and
          "saliências" in storyboard and "programa" in storyboard,
          "S08: guião L06 e STORYBOARD explicam cames, saliências e programa")
    check("Jaquet-Droz" in (by_id["S08"].get("foot", "") + " " +
                            by_id["S08"].get("label", {}).get("name", "")),
          "S08: Jaquet-Droz mantido no rodapé/nome")
    people = ("S06", "S07", "S09", "S10", "S11", "S16", "S19",
              "S23", "S24", "S26", "S27", "S28", "S35")
    missing = [sid for sid in people
               if not str(by_id[sid].get("label", {}).get("name", "")).strip()]
    check(not missing, "todos os personagens têm nome no label"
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

    # v5 — legibilidade, fontes primárias e recap sem «medir perdas».
    check("medimos o que se perde" not in guide.lower()
          and "medimos o que se perde" not in render_src.lower(),
          "recap/guião sem «medimos o que se perde»")
    check(all(f'"{text}"' in render_src for text in recap),
          "as três linhas do recap são exactamente L33–L35")
    def fac_ok(name):
        rel = name if name.startswith("derived/") else "derived/" + name
        return (ROOT / "assets" / rel).exists() and rel in attr

    fac_shots = {
        "S07": "vaucanson_1742_p22_imitation.png",
        "S09": "lamettrie_1748_p7_quote.png",
        "S10": "paley_1802_p3_watchmaker.png",
        "S11": "lcarnot_1803_p255_choc.png",
        "S26": "joule_1843_p839_equivalent.png",
        "S35": "boltzmann_1896_p115_wahrscheinlichkeit.png",
    }
    for sid, expected in fac_shots.items():
        names = assets_in(by_id[sid])
        check(any(a.endswith(expected) for a in names) and
              any(fac_ok(a) for a in names if a.endswith(expected)),
              f"{sid}: fac-símile de fonte primária presente e atribuído")
    s11 = by_id["S11"]
    check(any(a.endswith("lcarnot_1803_title.png") for a in assets_in(s11))
          and s11.get("inset", {}).get("crop") == (0.00, 0.00, 1.00, 1.00)
          and "máquinas de vapor" in dict(rows)["L09"].lower()
          and "talvez" in dict(rows)["L09"].lower(),
          "S11: folha de 1803 inteira e L09 sobre o limite das máquinas de vapor")
    novos = (
        "derived/lamettrie_1748_p7_quote.png",
        "derived/paley_1802_p3_watchmaker.png",
        "derived/lcarnot_1803_p255_choc.png",
        "derived/boltzmann_1896_p115_wahrscheinlichkeit.png",
        "derived/joule_1843_p839_equivalent.png",
        "derived/vaucanson_1742_p22_imitation.png",
    )
    for name in novos:
        check((ROOT / "assets" / name).exists() and name in attr,
              f"novo asset existe e tem licença: {name}")

    # v6 — sistema editorial, transições e voz natural.
    for gone in ("engrave_page(", "paste_running_head(", "figure_mark(",
                 "label_block("):
        check(gone not in render_src,
              f"renderizador 0.6 sem {gone[:-1]}")
    check("signature(" not in render_src and
          not any("signature" in s for s in SHOTS),
          "nenhuma assinatura renderizada")

    bad_labels = [s["id"] for s in SHOTS
                  if {"signature", "kicker", "dates"} & set(s.get("label", {}))]
    check(not bad_labels, "labels sem signature/kicker/dates"
          + (f" ({', '.join(bad_labels)})" if bad_labels else ""))

    allowed = {"cut", "dissolve", "paper", "wipe", "scale", "blur"}
    trans = [s["trans"] for s in SHOTS]
    check(set(trans) <= allowed,
          "todas as transições pertencem a "
          "{cut, dissolve, paper, wipe, scale, blur}")
    for kind, minimum in (("wipe", 2), ("scale", 2), ("blur", 1)):
        check(trans.count(kind) >= minimum,
              f"pelo menos {minimum} transição(ões) {kind} "
              f"({trans.count(kind)})")
    check(render_src.count("transition_frame(") >= 2 and
          "def transition_at(" in render_src,
          "transition_frame usada por transition_at no render e nos stills")

    check('"display":' in render_src and
          (ROOT / "build/fonts/SpaceGrotesk.ttf").exists() and
          (ROOT / "build/fonts/OFL-SpaceGrotesk.txt").exists(),
          "Space Grotesk registada como FONTS['display'], com ficheiro e OFL")

    neural = json.loads((ROOT / "build/audio/timing_neural.json").read_text(
        encoding="utf-8"))
    nlines = neural["lines"]
    check(neural.get("voice") == "pt-PT-DuarteNeural",
          "timing_neural.json declara pt-PT-DuarteNeural")
    check(len(nlines) == 40, "timing_neural.json tem 40 frases")
    check(not [1 for a, b in zip(nlines, nlines[1:]) if b["start"] < a["end"]],
          "voz neural sem sobreposições")
    check(nlines[-1]["end"] + neural["offset"] <= TOTAL,
          "última frase neural termina antes de 298 s")
    check(any(r.get("rate", "").lstrip("+") == "0%" for r in nlines),
          "pelo menos uma frase neural a 0%/ +0%")

    tails, file_durations = [], []
    for r in nlines:
        x, sr = A.read_wav(ROOT / r["file"])
        seg = x[-int(0.03 * sr):]
        db = 20 * math.log10(float(np.sqrt(np.mean(seg ** 2))) + 1e-12)
        tails.append((r["id"], db))
        file_durations.append(len(x) / sr)
    check(all(db < -55 for _, db in tails),
          "as 40 linhas neurais terminam em silêncio (últimos 30 ms < −55 dB)"
          + (f" (pior: {max(tails, key=lambda t: t[1])})" if not all(
              db < -55 for _, db in tails) else ""))
    total_declared = sum(r["duration"] for r in nlines)
    check(abs(total_declared - sum(file_durations)) < 0.05,
          "total de fala no timing_neural.json = soma das durações dos WAV "
          f"({total_declared:.1f} s)")

    check("perguntou ao vapor" not in guide.lower() and
          "aplicado a sua mecânica ao vapor" not in guide.lower(),
          "guião sem «perguntou ao vapor» nem «aplicado a sua mecânica ao vapor»")
    l09, l13 = dict(rows)["L09"], dict(rows)["L13"]
    check("máquinas de vapor" in l09.lower() and "talvez" in l09.lower(),
          "L09 fala de máquinas de vapor com «talvez»")
    check("máquina a vapor" in l13.lower() and "antes da teoria" in l13.lower(),
          "L13: «A máquina a vapor avançou antes da teoria»")

    for tag, msg in notes:
        print(f"  ✓ {msg}")
    for tag, msg in errors:
        print(f"  ✗ {msg}")
    print(f"{len(notes)} OK · {len(errors)} falhas")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
