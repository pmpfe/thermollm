#!/usr/bin/env python3
"""Gera a narração espeak-ng a partir de script/GUIAO.md (v0.2.0).

Não usa modelos generativos: espeak-ng é síntese de formantes por regras.
Cada frase é um ficheiro separado em build/audio/lines/LNN.wav, colocado
na linha temporal pelos tempos do guião. Substituir por voz humana = trocar
esses ficheiros, sem alterar a montagem.

Uso:  python3 script/make_voice.py [--force] [--preview]
"""

import argparse
import json
import re
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "script" / "GUIAO.md"
AUDIO = ROOT / "build" / "audio"
LINES = AUDIO / "lines"
TOTAL = 294.0  # 4:54
RATE = 22050
SPEED = 130
VOICE = "pt"

# Respelling usado SÓ como entrada do espeak-ng. As legendas mantêm a grafia
# correcta em script/GUIAO.md; isto não altera o texto visível nem o guião.
PRONUNCIA = {
    "Sadi Carnot": "Sádi Karnó",
    "Lazare Carnot": "Lazár Karnó",
    "Joule": "Djul",
    "Clapeyron": "Klaperón",
    "Clausius": "Klaózius",
    "Boltzmann": "Bóltsmann",
    "Jaquet-Droz": "Jaket Dró",
    "La Mettrie": "La Metrí",
    "Thomson": "Tomsen",
}


def tts_text(text):
    for wrong, right in PRONUNCIA.items():
        text = text.replace(wrong, right)
    return text


def parse_guide():
    rows = []
    for ln in GUIDE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*(L\d\d)\s*\|([^|]*)\|([^|]*)\|", ln)
        if not m:
            continue
        ident, stamp, text = m.group(1), m.group(2).strip(), m.group(3).strip()
        minutes, seconds = stamp.split(":")
        start = int(minutes) * 60 + float(seconds.replace(",", "."))
        rows.append({"id": ident, "start": start, "text": text, "words": len(text.split())})
    return rows


def duration(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def generate(rows, force):
    LINES.mkdir(parents=True, exist_ok=True)
    for row in rows:
        out = LINES / f"{row['id']}.wav"
        if force or not out.exists():
            subprocess.run(
                ["espeak-ng", "-v", VOICE, "-s", str(SPEED), "-w", str(out), tts_text(row["text"])],
                check=True,
                capture_output=True,
            )
        row["tts"] = tts_text(row["text"])
        row["file"] = str(out.relative_to(ROOT))
        row["end"] = round(row["start"] + duration(out), 3)
        row["duration"] = round(duration(out), 3)
    return rows


def preview(rows):
    """Mistura as frases numa faixa de 294 s, com silêncio entre elas."""
    n = int(TOTAL * RATE)
    buf = bytearray(n * 2)
    for row in rows:
        with wave.open(str(ROOT / row["file"])) as w:
            assert w.getframerate() == RATE, f"taxa inesperada em {row['file']}"
            pcm = w.readframes(w.getnframes())
        off = int(row["start"] * RATE) * 2
        for i in range(0, len(pcm), 2):
            pos = off + i
            if pos >= len(buf) - 1:
                break
            a = int.from_bytes(buf[pos : pos + 2], "little", signed=True)
            b = int.from_bytes(pcm[i : i + 2], "little", signed=True)
            s = max(-32768, min(32767, a + b))
            buf[pos : pos + 2] = s.to_bytes(2, "little", signed=True)
    out = AUDIO / "narration_preview.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(buf))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="regenera todos os WAV")
    ap.add_argument("--preview", action="store_true", help="gera a faixa completa de 4:54")
    args = ap.parse_args()

    rows = generate(parse_guide(), args.force)
    (AUDIO / "timing.json").write_text(
        json.dumps({"total": TOTAL, "voice": VOICE, "speed": SPEED, "lines": rows},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    words = sum(r["words"] for r in rows)
    speech = sum(r["duration"] for r in rows)
    print(f"Frases: {len(rows)} · palavras: {words} · fala: {speech:.1f}s · silêncio: {TOTAL - speech:.1f}s")
    for prev, cur in zip(rows, rows[1:]):
        gap = cur["start"] - prev["end"]
        if gap < 0:
            print(f"SOBREPOSIÇÃO: {prev['id']} → {cur['id']} ({gap:+.2f}s)")
        elif gap < 0.6:
            print(f"Transição curta: {prev['id']} → {cur['id']} ({gap:.2f}s)")
    if args.preview:
        print("Pré-visualização:", preview(rows).relative_to(ROOT))


if __name__ == "__main__":
    main()
