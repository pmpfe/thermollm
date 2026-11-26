#!/usr/bin/env python3
"""Voz neural opcional para «A Seta do Tempo» (v0.5).

Gera as 40 frases com edge-tts (Azure neural, pt-PT Raquel/Duarte), ajustando
a taxa de fala de cada frase ao intervalo já reservado no guião. As saídas
não alteram a linha temporal usada pelo renderizador:

    build/audio/lines_neural/LNN.wav   voz seca, 48 kHz mono
    build/audio/final_neural.wav       mistura normalizada, 298 s
    build/audio/timing_neural.json     tempos reais desta voz (referência)

Dependência: pip install edge-tts  (edge-tts 7.x; ligação à Internet).
A voz espeak-ng continua a ser a opção rule-based em build/audio.py.

Uso:  PYTHONPATH=<dir-com-edge-tts> python3 build/voice_neural.py
      python3 build/voice_neural.py --voice pt-PT-DuarteNeural
"""

import argparse
import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import audio as A  # noqa: E402
from timeline import OFFSET, TOTAL  # noqa: E402

AUDIO = A.AUDIO
LINES = AUDIO / "lines_neural"
DEFAULT_VOICE = "pt-PT-RaquelNeural"
# Da taxa mais lenta à mais rápida: escolhe-se a primeira que cabe no
# intervalo reservado, para manter o ritmo deliberadamente pausado.
RATES = ["-42%", "-38%", "-34%", "-30%", "-26%", "-22%", "-18%"]

# Sem ajustes de pontuação: desde v4 o sintetizador usa sempre o texto exacto
# do guião, que também serve de legenda.


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default=DEFAULT_VOICE,
                    choices=["pt-PT-RaquelNeural", "pt-PT-DuarteNeural"])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-normalize", action="store_true")
    return ap.parse_args()


def slot_seconds(row, nxt):
    """Intervalo disponível para a frase, com margem de segurança.

    A última frase não tem seguinte: usa o tempo que resta até ao fim do
    filme (em vez da duração antiga da referência).
    """
    if nxt is None:
        slot = TOTAL - row["start"] - 0.30
    else:
        slot = row.get("duration", 3.0) + 0.18
        slot = min(slot, nxt["start"] - row["start"] - 0.30)
    return max(1.6, slot)


def synthesize(text, voice, rate, dest):
    import edge_tts
    mid = dest.with_suffix(".mp3")
    for attempt in range(4):
        try:
            asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(mid)))
            break
        except Exception as exc:
            if attempt == 3:
                raise
            print(f"    nova tentativa ({exc.__class__.__name__})", file=sys.stderr)
            time.sleep(1.5 + attempt)
    af = ("silenceremove=start_periods=1:start_duration=0.08:start_threshold=-52dB,"
          "areverse,silenceremove=start_periods=1:start_duration=0.08:"
          "start_threshold=-52dB,areverse,"
          "highpass=f=72,lowpass=f=10000,"
          "equalizer=f=240:t=q:w=1.0:g=-1.6,"
          "equalizer=f=3100:t=q:w=1.1:g=1.6,"
          "acompressor=threshold=0.11:ratio=2.2:attack=6:release=110")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mid),
         "-af", af, "-ar", str(A.SR), "-ac", "1", str(dest)],
        check=True,
    )
    mid.unlink(missing_ok=True)
    x, sr = A.read_wav(dest)
    assert sr == A.SR
    return len(x) / A.SR


def generate_rows(rows, voice, force):
    LINES.mkdir(parents=True, exist_ok=True)
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        sys.exit("edge-tts não instalado: pip install edge-tts")
    timing = json.loads((AUDIO / "timing.json").read_text(encoding="utf-8"))
    ref = {r["id"]: r for r in timing["lines"]}

    for i, row in enumerate(rows):
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        # O texto vem sempre do guião: a referência só dá entrada e duração.
        if row["id"] in ref:
            row["start"] = ref[row["id"]]["start"]
            row["duration"] = ref[row["id"]]["duration"]
        slot = slot_seconds(row, nxt)
        out = LINES / f"{row['id']}.wav"
        choice = None
        if not force and out.exists():
            x, _ = A.read_wav(out)
            choice = ("existente", len(x) / A.SR)
        else:
            for rate in RATES:
                tmp = LINES / f"_try_{row['id']}.wav"
                dur = synthesize(row["text"], voice, rate, tmp)
                if dur <= slot:
                    tmp.replace(out)
                    choice = (rate, dur)
                    break
                tmp.unlink(missing_ok=True)
            if choice is None:
                # Nem a taxa mais lenta cabe: usa o último resultado.
                tmp = LINES / f"_try_{row['id']}.wav"
                dur = synthesize(row["text"],
                                 voice, RATES[-1], tmp)
                tmp.replace(out)
                choice = (RATES[-1], dur)
        row["rate"] = choice[0]
        row["duration"] = round(choice[1], 3)
        row["end"] = round(row["start"] + row["duration"], 3)
        row["slot"] = round(slot, 3)
        row["file"] = str(out.relative_to(ROOT))
        print(f"  {row['id']}  {choice[0]:>9}  {choice[1]:5.2f}s / {slot:5.2f}s")
    return rows


def main():
    args = parse_args()
    rows = generate_rows(A.parse_guide(), args.voice, args.force)
    n = int(TOTAL * A.SR)
    narr = np.zeros(n, dtype=np.float32)
    ir = A.make_ir()
    for row in rows:
        x, _ = A.read_wav(ROOT / row["file"])
        wet = A.convolve(x, ir)
        y = (1 - A.WET) * x + A.WET * wet
        off = int(round((row["start"] + OFFSET) * A.SR))
        end = min(n, off + len(y))
        if off < n:
            narr[off:end] += y[:end - off]
        row["placed"] = round(row["start"] + OFFSET, 3)
    peak = float(np.max(np.abs(narr))) or 1.0
    if peak > 0.98:
        narr *= 0.98 / peak
    A.write_wav(AUDIO / "narration_neural.wav", narr)

    amb = A.ambient(n)
    amb *= 0.55
    mix = np.zeros((2, n), dtype=np.float32)
    mix += amb
    mix[0] += narr
    mix[1] += narr
    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > 0.95:
        mix *= 0.95 / peak
    A.write_wav(AUDIO / "mixed_neural.wav", mix)
    final = AUDIO / ("mixed_neural.wav" if args.no_normalize else "final_neural.wav")
    if not args.no_normalize:
        A.normalize(AUDIO / "mixed_neural.wav", final)

    (AUDIO / "timing_neural.json").write_text(
        json.dumps({"total": TOTAL, "offset": OFFSET, "voice": args.voice,
                    "engine": "edge-tts", "lines": rows},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    speech = sum(r["duration"] for r in rows)
    print(f"Frases: {len(rows)} · fala: {speech:.1f}s · silêncio: {TOTAL - speech:.1f}s")
    for prev, cur in zip(rows, rows[1:]):
        gap = cur["start"] - prev["end"]
        if gap < 0:
            print(f"SOBREPOSIÇÃO: {prev['id']} → {cur['id']} ({gap:+.2f}s)")
    print("Áudio:", final.relative_to(ROOT))


if __name__ == "__main__":
    main()
