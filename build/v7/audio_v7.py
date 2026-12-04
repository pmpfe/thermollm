#!/usr/bin/env python3
"""Áudio para TermoLLM v7 — narração PT-PT + banda sonora procedural sincronizada.

Gera:
  build/v7/audio/lines/LNN.wav   voz seca 48 kHz mono (edge-tts DuarteNeural ou espeak-ng)
  build/v7/audio/score.wav       banda sonora e efeitos procedurais 48 kHz estéreo (sem genAI)
  build/v7/audio/final.wav       mistura normalizada (-16 LUFS, -1,5 dBTP)
  build/v7/audio/timing.json     tempos exactos para o renderizador

Uso:
  PYTHONPATH=/tmp/opencode/edge_new build/perf/.venv/bin/python build/v7/audio_v7.py --force
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from script_v7 import LINES, TOTAL  # noqa: E402

AUDIO_DIR = HERE / "audio"
LINES_DIR = AUDIO_DIR / "lines"
SR = 48000
DEFAULT_VOICE = "pt-PT-DuarteNeural"
RATES = ["+0%", "-4%", "-8%", "-12%"]
SEED = 20261203

PRONUNCIA_ESPEAK = {
    "Sadi Carnot": "Sádi Karnó",
    "Lazare Carnot": "Lazár Karnó",
    "Joule": "Djul",
    "Clapeyron": "Klaperón",
    "Clausius": "Klaózius",
    "Boltzmann": "Bóltsmann",
    "Jaquet-Droz": "Jaket Dró",
    "La Mettrie": "La Metrí",
    "Thomson": "Tomsen",
    "Vaucanson": "Vôkansón",
    "Landauer": "Landáuer",
}


def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        assert w.getnchannels() == 1
        assert w.getframerate() == SR
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        return pcm.astype(np.float32) / 32768.0


def write_wav(path: Path, x: np.ndarray, sr: int = SR) -> None:
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 1:
        x = x[None, :]
    pcm = np.clip(x.T, -1.0, 1.0)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(x.shape[0])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((pcm * 32767.0).astype("<i2").tobytes())


def trim_rms(x: np.ndarray, sr: int = SR) -> np.ndarray:
    """Recorte por envelope RMS (20 ms, −45 dB) + 50 ms margem silenciosa."""
    block = int(0.02 * sr)
    n = len(x) // block
    if n <= 0:
        return x
    rms = np.sqrt(np.mean(x[: n * block].reshape(n, block) ** 2, axis=1))
    active = np.flatnonzero(rms > 10 ** (-45 / 20))
    if not active.size:
        return x
    margin = int(0.05 * sr)
    i0 = int(active[0]) * block
    i1 = (int(active[-1]) + 1) * block
    z = np.zeros(margin, dtype=np.float32)
    return np.concatenate([z, x[i0:i1], z])


def synth_neural_line(text: str, voice: str, rate: str, dest: Path) -> float:
    import edge_tts

    mp3 = dest.with_suffix(".mp3")
    for attempt in range(4):
        try:
            asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(mp3)))
            break
        except Exception as exc:
            if attempt == 3:
                raise
            print(f"  retry {exc.__class__.__name__}", file=sys.stderr)
            time.sleep(1.5 + attempt)

    af = (
        "highpass=f=80,lowpass=f=12500,"
        "equalizer=f=220:t=q:w=1.0:g=-1.2,"
        "equalizer=f=3200:t=q:w=0.9:g=1.4,"
        "acompressor=threshold=0.12:ratio=1.8:attack=8:release=120"
    )
    tmp_wav = dest.with_suffix(".tmp.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3),
         "-af", af, "-ar", str(SR), "-ac", "1", str(tmp_wav)],
        check=True,
    )
    mp3.unlink(missing_ok=True)
    x = trim_rms(read_wav_mono(tmp_wav))
    tmp_wav.unlink(missing_ok=True)
    write_wav(dest, x)
    return len(x) / SR


def synth_espeak_line(text: str, dest: Path) -> float:
    t = text
    for k, v in PRONUNCIA_ESPEAK.items():
        t = t.replace(k, v)
    raw = dest.with_suffix(".raw.wav")
    subprocess.run(
        ["espeak-ng", "-v", "pt", "-s", "128", "-p", "44", "-g", "1", "-a", "175",
         "-w", str(raw), t],
        check=True,
        capture_output=True,
    )
    af = (
        "highpass=f=78,lowpass=f=9800,"
        "equalizer=f=240:t=q:w=1.0:g=-2.0,"
        "equalizer=f=3100:t=q:w=1.1:g=2.4,"
        "acompressor=threshold=0.10:ratio=2.4:attack=6:release=110"
    )
    tmp_wav = dest.with_suffix(".tmp.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
         "-af", af, "-ar", str(SR), "-ac", "1", str(tmp_wav)],
        check=True,
    )
    raw.unlink(missing_ok=True)
    x = trim_rms(read_wav_mono(tmp_wav))
    tmp_wav.unlink(missing_ok=True)
    write_wav(dest, x)
    return len(x) / SR


def generate_lines(force: bool = False, rule_based: bool = False) -> list[dict]:
    LINES_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, (lid, start, text, spec, no_sub) in enumerate(LINES):
        nxt_start = LINES[i + 1][1] if i + 1 < len(LINES) else TOTAL - 0.35
        slot = max(1.6, nxt_start - start - 0.30)
        wav = LINES_DIR / f"{lid}.wav"
        rate_used = "espeak" if rule_based else "+0%"
        if not force and wav.exists():
            dur = len(read_wav_mono(wav)) / SR
        elif rule_based:
            dur = synth_espeak_line(text, wav)
        else:
            chosen = False
            for r in RATES:
                tmp = LINES_DIR / f"_try_{lid}.wav"
                dur = synth_neural_line(text, DEFAULT_VOICE, r, tmp)
                if dur <= slot:
                    tmp.replace(wav)
                    rate_used = r
                    chosen = True
                    break
                tmp.unlink(missing_ok=True)
            if not chosen:
                tmp = LINES_DIR / f"_try_{lid}.wav"
                dur = synth_neural_line(text, DEFAULT_VOICE, RATES[-1], tmp)
                tmp.replace(wav)
                rate_used = RATES[-1]
        rows.append({
            "id": lid,
            "start": round(start, 3),
            "end": round(start + dur, 3),
            "duration": round(dur, 3),
            "slot": round(slot, 3),
            "rate": rate_used,
            "spec": spec,
            "no_sub": no_sub,
            "text": text,
            "file": str(wav.relative_to(ROOT)),
        })
        flag = " [OVER!]" if dur > slot else ""
        print(f"  {lid}  {start:6.2f}s  {rate_used:>6}  {dur:5.2f}s / {slot:5.2f}s{flag}")
    return rows


# ── Banda sonora procedural + SFX sincronizados ───────────────────────────
def make_ir(duration: float = 1.4, decay: float = 0.36) -> np.ndarray:
    rng = np.random.default_rng(SEED + 7)
    n = int(duration * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ir = rng.standard_normal(n).astype(np.float32) * np.exp(-t / decay)
    for delay, gain in ((0.013, 0.55), (0.027, 0.40), (0.043, 0.28),
                        (0.067, 0.20), (0.097, 0.13), (0.141, 0.08)):
        idx = int(delay * SR)
        if idx < n:
            ir[idx] += gain
    fade_in = int(0.005 * SR)
    ir[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    ir /= math.sqrt(float(np.sum(ir ** 2)) + 1e-9)
    return ir


def convolve_fft(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)
    return y[: len(x)].astype(np.float32)


def add_pluck(buf: np.ndarray, t0: float, freq: float, dur: float = 1.8,
              amp: float = 0.08, pan: float = 0.0, bright: float = 2.4) -> None:
    """Tom cristalino tipo corda/campânula FM com envelope exponencial."""
    i0 = int(t0 * SR)
    n = min(int(dur * SR), buf.shape[1] - i0)
    if i0 < 0 or n <= 64:
        return
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (dur * 0.28))
    mod = 0.45 * np.exp(-t / 0.14) * np.sin(2 * np.pi * freq * bright * t)
    sig = amp * env * (
        0.72 * np.sin(2 * np.pi * freq * t + mod)
        + 0.28 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.22)
    )
    gL = math.sqrt(0.5 * (1.0 - max(-1.0, min(1.0, pan))))
    gR = math.sqrt(0.5 * (1.0 + max(-1.0, min(1.0, pan))))
    buf[0, i0 : i0 + n] += sig * gL
    buf[1, i0 : i0 + n] += sig * gR


def add_tick(buf: np.ndarray, t0: float, freq: float = 2600.0,
             amp: float = 0.07, pan: float = 0.0) -> None:
    """Impulso mecânico de escape de relógio / came metálica."""
    i0 = int(t0 * SR)
    n = min(int(0.055 * SR), buf.shape[1] - i0)
    if i0 < 0 or n <= 16:
        return
    t = np.arange(n, dtype=np.float32) / SR
    env = np.exp(-t / 0.008)
    sig = amp * env * (
        0.6 * np.sin(2 * np.pi * freq * t)
        + 0.4 * np.sin(2 * np.pi * freq * 1.58 * t)
    )
    gL = math.sqrt(0.5 * (1.0 - pan))
    gR = math.sqrt(0.5 * (1.0 + pan))
    buf[0, i0 : i0 + n] += sig * gL
    buf[1, i0 : i0 + n] += sig * gR


def add_pad_section(buf: np.ndarray, t_start: float, t_end: float,
                    freqs: list[float], amp: float = 0.045,
                    fade: float = 2.5, warm: float = 0.5) -> None:
    """Pad harmónico estéreo analógico com desvio subtil e respiração LFO."""
    i0 = max(0, int(t_start * SR))
    i1 = min(buf.shape[1], int(t_end * SR))
    n = i1 - i0
    if n <= 0:
        return
    t = np.arange(n, dtype=np.float32) / SR
    env = np.ones(n, dtype=np.float32)
    nf = min(int(fade * SR), n // 2)
    if nf > 0:
        ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, nf, dtype=np.float32))
        env[:nf] *= ramp
        env[-nf:] *= ramp[::-1]

    for ch in range(2):
        detune = 1.0 + (0.0018 if ch == 0 else -0.0018)
        x = np.zeros(n, dtype=np.float32)
        for k, f in enumerate(freqs):
            w = 1.0 / (1.0 + 0.35 * k)
            lfo = 1.0 + 0.25 * np.sin(2 * np.pi * (0.05 + 0.017 * k) * t + ch * 1.2 + k)
            ph = 0.7 * k + ch * 1.1
            f_ch = f * detune
            x += w * lfo * (
                np.sin(2 * np.pi * f_ch * t + ph)
                + warm * 0.18 * np.sin(4 * np.pi * f_ch * t + ph * 1.3)
            )
        buf[ch, i0:i1] += (amp / max(1.0, math.sqrt(len(freqs)))) * env * x


def build_score(n_samples: int) -> np.ndarray:
    """Compõe a banda sonora e SFX sincronizados com os 240 s de script_v7."""
    rng = np.random.default_rng(SEED)
    dry = np.zeros((2, n_samples), dtype=np.float32)
    t_all = np.arange(n_samples, dtype=np.float32) / SR

    # 1) Textura de ar/vinil muito subtil em todo o filme
    air = rng.standard_normal(n_samples).astype(np.float32)
    air = np.convolve(air, np.ones(110, dtype=np.float32) / 110.0, mode="same")
    dry[0] += 0.0045 * air
    dry[1] += 0.0045 * np.roll(air, 480)

    # 2) Progressão harmónica por actos (Ré dórico / menor)
    # Prólogo (0-22s): D2-A2-E3-F3
    add_pad_section(dry, 0.0, 23.0, [73.42, 110.00, 164.81, 174.61], amp=0.050, fade=2.0)
    # Ato I Autómatos (21-56s): D2-A2-C3-F3-A3
    add_pad_section(dry, 21.0, 57.0, [73.42, 110.00, 130.81, 174.61, 220.0], amp=0.042, fade=2.5)
    # Ato II Vapor & Carnot (55-84s): G1-D2-A2-D3-Bb3 (tensão industrial)
    add_pad_section(dry, 55.0, 85.0, [49.00, 73.42, 110.00, 146.83, 233.08], amp=0.052, fade=2.5, warm=0.75)
    # Ato III Abstracção & Ciclo (83-122s): F2-C3-G3-A3-E4 (luminoso, puro)
    add_pad_section(dry, 83.0, 123.0, [87.31, 130.81, 196.00, 220.00, 329.63], amp=0.048, fade=2.5, warm=0.25)
    # Ato IV As Leis & Entropia (121-158s): Bb1-F2-C3-D3-A3
    add_pad_section(dry, 121.0, 159.0, [58.27, 87.31, 130.81, 146.83, 220.00], amp=0.052, fade=2.5)
    # Ato V Cosmos & Boltzmann (157-192s): D2-A2-E3-G3-C4
    add_pad_section(dry, 157.0, 193.0, [73.42, 110.00, 164.81, 196.00, 261.63], amp=0.050, fade=3.0)
    # Ato VI Preço do Pensamento (191-240s): A1-E2-A2-D3-E3-F#3-C#4 (acorde suspenso em aberto)
    add_pad_section(dry, 191.0, 240.0, [55.00, 82.41, 110.00, 146.83, 164.81, 185.00, 277.18], amp=0.052, fade=3.0, warm=0.3)

    # 3) Eventos musicais & SFX sincronizados
    # Prólogo: tiquetaque acelerado (4s -> 15.5s) e pulso do pêndulo (12 -> 21s)
    tc = 4.2
    dt = 0.85
    while tc < 14.8:
        pan = 0.25 * math.sin(tc * 2.0)
        add_tick(dry, tc, freq=2200.0 + (tc - 4.2) * 90.0, amp=0.045, pan=pan)
        tc += dt
        dt = max(0.14, dt * 0.87)
    for k in range(8):
        add_tick(dry, 12.5 + k * 1.0, freq=1450.0 if k % 2 == 0 else 1750.0, amp=0.055, pan=-0.2 if k % 2 == 0 else 0.2)

    # Ato I (22-55s): arpejo mecânico tipo caixa de música / cames de Jaquet-Droz
    notes_auto = [293.66, 349.23, 440.00, 523.25, 440.00, 329.63, 392.00, 440.00]
    for i, t0 in enumerate(np.arange(23.0, 50.0, 1.35)):
        f = notes_auto[i % len(notes_auto)]
        add_pluck(dry, float(t0), f, dur=1.9, amp=0.045, pan=0.35 * math.sin(i * 0.9), bright=2.0)
        if 32.0 <= t0 <= 42.5:
            add_tick(dry, float(t0) + 0.32, freq=3100.0, amp=0.025, pan=0.45)

    # Dobradiça especulativa 50.5s
    add_pluck(dry, 50.6, 220.0, dur=4.5, amp=0.075, pan=0.0, bright=1.5)

    # Ato II (56-84s): pulso rítmico de vapor/pistão discreto
    for i, t0 in enumerate(np.arange(57.0, 76.0, 0.95)):
        i0 = int(t0 * SR)
        nb = int(0.18 * SR)
        if i0 + nb < n_samples:
            tb = np.arange(nb, dtype=np.float32) / SR
            noise_b = rng.standard_normal(nb).astype(np.float32)
            noise_b = np.convolve(noise_b, np.ones(45, dtype=np.float32) / 45.0, mode="same")
            env_b = (tb / 0.04) * np.exp(-tb / 0.045)
            dry[0, i0 : i0 + nb] += 0.024 * env_b * noise_b
            dry[1, i0 : i0 + nb] += 0.024 * env_b * noise_b
        if i % 2 == 0:
            add_pluck(dry, float(t0), 73.42, dur=1.2, amp=0.055, pan=-0.15, bright=1.0)

    # Sadi 1824 entrada (76.5s) & citação (84.0s)
    add_pluck(dry, 76.6, 293.66, dur=3.5, amp=0.07, pan=-0.2)
    add_pluck(dry, 84.1, 440.00, dur=4.0, amp=0.07, pan=0.2)

    # Ato III (96-122s): pulsos puros do ciclo P-V (4 tempos por ciclo)
    cycle_notes = [261.63, 329.63, 392.00, 329.63]
    for i, t0 in enumerate(np.arange(96.5, 121.0, 1.5)):
        add_pluck(dry, float(t0), cycle_notes[i % 4], dur=2.2, amp=0.048, pan=0.3 * math.cos(i * 1.57), bright=1.5)

    # Ato IV (122-158s): Joule, Thomson & sino grave em Clausius 1865 (139s & 145s)
    add_pluck(dry, 122.2, 220.00, dur=2.5, amp=0.06, pan=-0.2)
    add_pluck(dry, 131.2, 196.00, dur=2.8, amp=0.06, pan=0.2)
    add_pluck(dry, 139.2, 146.83, dur=4.5, amp=0.085, pan=0.0, bright=2.5)
    add_pluck(dry, 145.2, 293.66, dur=5.0, amp=0.075, pan=0.0, bright=2.0)

    # Ato V (158-174s): nuvem granular de microestados (partículas acústicas)
    for k in range(52):
        tk = 159.0 + (k / 52.0) * 14.0
        fk = float(rng.choice([293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25]))
        pan = float(rng.uniform(-0.85, 0.85))
        add_pluck(dry, tk, fk, dur=0.9, amp=0.024, pan=pan, bright=2.2)

    # Boltzmann S = k log W (173.5s) e Cosmos (182s)
    add_pluck(dry, 173.7, 146.83, dur=4.2, amp=0.08, pan=0.1)
    add_pluck(dry, 182.2, 220.00, dur=4.8, amp=0.065, pan=-0.1)

    # Ato VI (192-240s): 3 lições -> Landauer bit erasure (204-214s) -> Perguntas em aberto
    for t0, f in ((192.2, 293.66), (195.8, 329.63), (199.4, 440.00)):
        add_pluck(dry, t0, f, dur=2.5, amp=0.06, pan=0.0)
    # Impulso digital Landauer (apagamento 0/1 -> 0)
    for t_erase in (206.5, 209.5, 212.5):
        add_tick(dry, t_erase, freq=3800.0, amp=0.07, pan=0.0)
        add_pluck(dry, t_erase + 0.02, 587.33, dur=1.6, amp=0.05, pan=0.0, bright=3.0)

    # Notas finais esparsas e acorde em aberto
    for t0, f in ((215.2, 329.63), (221.2, 369.99), (227.7, 440.00), (234.0, 293.66)):
        add_pluck(dry, t0, f, dur=5.5, amp=0.068, pan=0.0, bright=1.4)

    # Convolução estéreo leve para dar espaço de sala ao score
    ir = make_ir(duration=1.6, decay=0.40)
    wetL = convolve_fft(dry[0], ir)
    wetR = convolve_fft(dry[1], np.roll(ir, 17))
    score = 0.72 * dry + 0.28 * np.stack([wetL, wetR])

    # Fade in / fade out global
    fi = int(1.8 * SR)
    fo = int(3.5 * SR)
    score[:, :fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    score[:, -fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    return score


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--rule-based", action="store_true", help="usar espeak-ng em vez de edge-tts")
    args = ap.parse_args()

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    print("1/3 Sintetizar falas...")
    rows = generate_lines(force=args.force, rule_based=args.rule_based)

    n = int(TOTAL * SR)
    narr = np.zeros(n, dtype=np.float32)
    ir = make_ir(duration=0.85, decay=0.22)
    for row in rows:
        x = read_wav_mono(ROOT / row["file"])
        y = 0.86 * x + 0.14 * convolve_fft(x, ir)
        off = int(round(row["start"] * SR))
        end = min(n, off + len(y))
        if off < n:
            narr[off:end] += y[: end - off]

    peak = float(np.max(np.abs(narr))) or 1.0
    if peak > 0.96:
        narr *= 0.96 / peak

    print("2/3 Compor banda sonora procedural e efeitos sincronizados...")
    score = build_score(n)
    write_wav(AUDIO_DIR / "score.wav", score)

    # Ducking suave da música quando a narração está activa (O(N) com cumsum)
    win = int(0.25 * SR)
    cs = np.cumsum(np.pad(np.abs(narr), (win, 0)), dtype=np.float64)
    smooth_env = ((cs[win:] - cs[:-win]) / win).astype(np.float32)
    speech_active = np.clip(smooth_env / 0.035, 0.0, 1.0)
    duck = 1.0 - 0.38 * speech_active
    score_ducked = score * duck[None, :]

    mix = score_ducked * 0.90 + np.stack([narr, narr]) * 0.85
    peak_m = float(np.max(np.abs(mix))) or 1.0
    if peak_m > 0.92:
        mix *= 0.92 / peak_m

    mixed_wav = AUDIO_DIR / "mixed.wav"
    final_wav = AUDIO_DIR / "final.wav"
    write_wav(mixed_wav, mix)

    print("3/3 Normalizar EBU R128 (-16 LUFS, -1,5 dBTP)...")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mixed_wav),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.841:level=false",
         "-ar", str(SR), "-ac", "2", str(final_wav)],
        check=True,
    )

    (AUDIO_DIR / "timing.json").write_text(
        json.dumps({"total": TOTAL, "fps": 25, "voice": "espeak-ng" if args.rule_based else DEFAULT_VOICE,
                    "lines": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    speech_tot = sum(r["duration"] for r in rows)
    words = sum(len(r["text"].split()) for r in rows)
    print(f"OK: {len(rows)} falas · {words} palavras · fala {speech_tot:.1f}s / {TOTAL:.0f}s")
    for a, b in zip(rows, rows[1:]):
        gap = b["start"] - a["end"]
        if gap < 0:
            print(f"  AVISO SOBREPOSIÇÃO: {a['id']} -> {b['id']} ({gap:+.2f}s)")


if __name__ == "__main__":
    main()
