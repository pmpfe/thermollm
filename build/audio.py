#!/usr/bin/env python3
"""Narração, ambiente e mistura final de «A Seta do Tempo» (v0.4).

A voz é espeak-ng — síntese de formantes por regras, sem modelos
generativos.  Cada frase é gerada a partir de script/GUIAO.md, passada por
um filtro de voz (EQ + compressão suave), convolvida com uma pequena
resposta ao impulso sintética e colocada na linha temporal com OFFSET.

Saídas em build/audio/:
    lines/LNN.wav      voz seca, 48 kHz
    narration.wav      voz processada, 298 s
    ambient.wav        leito sintético, 298 s
    mixed.wav          mistura antes da normalização
    final.wav          48 kHz, −16 LUFS, −1,5 dBTP
    timing.json        tempos do guião (sem OFFSET), durações reais
"""

import argparse
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
from timeline import OFFSET, TOTAL  # noqa: E402

GUIDE = ROOT / "script" / "GUIAO.md"
AUDIO = ROOT / "build" / "audio"
LINES = AUDIO / "lines"
SR = 48000
VOICE = "pt"
SPEED = 128
PITCH = 44
GAP = 1
AMPLITUDE = 175
SEED = 20261126
WET = 0.15

# Respelling apenas para a entrada do espeak-ng.  O texto visível e o guião
# mantêm a grafia correcta.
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
        rows.append({"id": ident, "start": start, "text": text,
                     "words": len(text.split())})
    return rows


def read_wav(path):
    with wave.open(str(path)) as w:
        assert w.getnchannels() == 1, f"esperado mono em {path}"
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        return pcm.astype(np.float32) / 32768.0, w.getframerate()


def write_wav(path, x, sr=SR):
    """x: mono (n,) ou estéreo (2, n)."""
    x = np.asarray(x)
    if x.ndim == 1:
        x = x[None, :]
    pcm = np.clip(x.T, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(x.shape[0])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((pcm * 32767).astype("<i2").tobytes())


def ffmpeg_filter(src, dst, af):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
         "-af", af, "-ar", str(SR), "-ac", "1", str(dst)],
        check=True,
    )


def generate_lines(rows, force=False):
    LINES.mkdir(parents=True, exist_ok=True)
    settings_path = AUDIO / "voice_settings.json"
    settings = dict(voice=VOICE, speed=SPEED, pitch=PITCH, gap=GAP,
                    amplitude=AMPLITUDE)
    old = None
    if settings_path.exists():
        try:
            old = json.loads(settings_path.read_text(encoding="utf-8"))
        except Exception:
            old = None
    regenerate = force or old != settings

    for row in rows:
        raw = LINES / f"{row['id']}_raw.wav"
        out = LINES / f"{row['id']}.wav"
        if regenerate or not raw.exists():
            subprocess.run(
                ["espeak-ng", "-v", VOICE, "-s", str(SPEED),
                 "-p", str(PITCH), "-g", str(GAP), "-a", str(AMPLITUDE),
                 "-w", str(raw), tts_text(row["text"])],
                check=True, capture_output=True,
            )
        # Voz: corta rumble e sibilância, dá presença e comprime de leve.
        af = ("highpass=f=78,lowpass=f=9800,"
              "equalizer=f=240:t=q:w=1.0:g=-2.0,"
              "equalizer=f=3100:t=q:w=1.1:g=2.4,"
              "acompressor=threshold=0.10:ratio=2.4:attack=6:release=110")
        if regenerate or not out.exists() or out.stat().st_mtime < raw.stat().st_mtime:
            ffmpeg_filter(raw, out, af)
        x, _ = read_wav(out)
        row["tts"] = tts_text(row["text"])
        row["file"] = str(out.relative_to(ROOT))
        row["duration"] = round(len(x) / SR, 3)
        row["end"] = round(row["start"] + row["duration"], 3)

    settings_path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    return rows


def make_ir():
    """Pequena sala: reflexões iniciais + cauda exponencial."""
    rng = np.random.default_rng(SEED + 1)
    n = int(0.85 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ir = rng.standard_normal(n).astype(np.float32) * np.exp(-t / 0.23)
    for delay, gain in ((0.011, 0.55), (0.023, 0.38), (0.037, 0.26),
                        (0.053, 0.18), (0.071, 0.12)):
        i = int(delay * SR)
        ir[i] += gain
    ir[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR), dtype=np.float32)
    ir /= math.sqrt(float(np.sum(ir ** 2)) + 1e-9)
    return ir


def convolve(x, ir):
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)
    return y[:len(x)].astype(np.float32)


def ambient(n):
    """Drone aditivo, estéreo, muito discreto.  Sem música e sem genAI."""
    rng = np.random.default_rng(SEED)
    t = np.arange(n, dtype=np.float32) / SR
    freqs = [55.0, 82.41, 110.0, 146.83, 164.81, 220.0]
    out = np.zeros((2, n), dtype=np.float32)
    for ch in range(2):
        x = np.zeros(n, dtype=np.float32)
        for i, f in enumerate(freqs):
            phase = rng.uniform(0, 2 * np.pi) + ch * 0.7
            lfo = 1.0 + 0.35 * np.sin(2 * np.pi * (0.017 + 0.006 * i) * t + phase)
            x += (0.0060 / (1 + i * 0.40)) * lfo * np.sin(
                2 * np.pi * (f + ch * 0.07) * t + phase)
        # ar/ruído de sala, filtrado por média móvel
        air = rng.standard_normal(n).astype(np.float32)
        k = 96
        air = np.convolve(air, np.ones(k, dtype=np.float32) / k, mode="same")
        x += 0.0060 * air
        out[ch] = x
    fade = int(2.5 * SR)
    out[:, :fade] *= np.linspace(0, 1, fade, dtype=np.float32)
    out[:, -fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    return out


def normalize(src, dst):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,"
                "alimiter=limit=0.841:level=false",
         "-ar", str(SR), "-ac", "2", str(dst)],
        check=True,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="regenera a voz")
    ap.add_argument("--no-normalize", action="store_true")
    args = ap.parse_args()

    AUDIO.mkdir(parents=True, exist_ok=True)
    rows = generate_lines(parse_guide(), args.force)
    n = int(TOTAL * SR)
    narr = np.zeros(n, dtype=np.float32)
    ir = make_ir()

    for row in rows:
        x, sr = read_wav(ROOT / row["file"])
        assert sr == SR
        wet = convolve(x, ir)
        y = (1 - WET) * x + WET * wet
        off = int(round((row["start"] + OFFSET) * SR))
        end = min(n, off + len(y))
        if off < n:
            narr[off:end] += y[:end - off]
        row["placed"] = round(row["start"] + OFFSET, 3)

    peak = float(np.max(np.abs(narr))) or 1.0
    if peak > 0.98:
        narr *= 0.98 / peak
    write_wav(AUDIO / "narration.wav", narr)

    amb = ambient(n)
    amb *= 0.55
    write_wav(AUDIO / "ambient.wav", amb)

    mix = np.zeros((2, n), dtype=np.float32)
    mix += amb
    mix[0] += narr
    mix[1] += narr
    # headroom antes do loudnorm
    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > 0.95:
        mix *= 0.95 / peak
    write_wav(AUDIO / "mixed.wav", mix)

    if args.no_normalize:
        final = AUDIO / "final.wav"
        write_wav(final, mix)
    else:
        normalize(AUDIO / "mixed.wav", AUDIO / "final.wav")

    (AUDIO / "timing.json").write_text(
        json.dumps({"total": TOTAL, "offset": OFFSET, "voice": VOICE,
                    "speed": SPEED, "pitch": PITCH, "lines": rows},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    words = sum(r["words"] for r in rows)
    speech = sum(r["duration"] for r in rows)
    print(f"Frases: {len(rows)} · palavras: {words} · fala: {speech:.1f}s "
          f"· silêncio: {TOTAL - speech:.1f}s")
    for prev, cur in zip(rows, rows[1:]):
        gap = cur["start"] - prev["end"]
        if gap < 0:
            print(f"SOBREPOSIÇÃO: {prev['id']} → {cur['id']} ({gap:+.2f}s)")
        elif gap < 0.5:
            print(f"Transição curta: {prev['id']} → {cur['id']} ({gap:.2f}s)")
    print("Áudio:", (AUDIO / "final.wav").relative_to(ROOT))


if __name__ == "__main__":
    main()
