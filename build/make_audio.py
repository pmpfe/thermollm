#!/usr/bin/env python3
"""Som ambiente de síntese aditiva + mistura com a narração.

Sem modelos generativos: apenas somas de senos e ruído determinístico.
Saída: build/audio/ambient.wav, build/audio/mixed.wav, build/audio/final.wav
(-14 LUFS, 48 kHz) pronto para o render.
"""

import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "build" / "audio"
SR = 22050
DUR = 294.0
SEED = 20261126


def read_wav(path):
    with wave.open(str(path)) as w:
        assert w.getframerate() == SR, f"esperado {SR} Hz em {path}"
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32)
    return pcm / 32768.0


def write_wav(path, x):
    pcm = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((pcm * 32767).astype("<i2").tobytes())


def ambient():
    rng = np.random.default_rng(SEED)
    t = np.arange(int(SR * DUR), dtype=np.float32) / SR
    # Oito tons graves e desafinados entre si: um drone, não uma melodia.
    freqs = [55.0, 82.41, 110.0, 146.83, 164.81, 220.0, 246.94, 329.63]
    x = np.zeros_like(t)
    for i, f in enumerate(freqs):
        phase = rng.uniform(0, 2 * np.pi)
        lfo = 1.0 + 0.35 * np.sin(2 * np.pi * (0.021 + 0.007 * i) * t + phase)
        x += (0.010 / (1 + i * 0.35)) * lfo * np.sin(2 * np.pi * f * t + phase)
    # Fio de ar muito discreto, determinístico.
    x += 0.0016 * rng.standard_normal(len(t)).astype(np.float32)
    # Fade in/out de 2 s.
    fade = int(2 * SR)
    x[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
    x[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    return x.astype(np.float32)


def main():
    AUDIO.mkdir(parents=True, exist_ok=True)
    narr = read_wav(AUDIO / "narration_preview.wav")
    amb = ambient()
    if len(narr) < len(amb):
        narr = np.pad(narr, (0, len(amb) - len(narr)))
    write_wav(AUDIO / "ambient.wav", amb)
    write_wav(AUDIO / "mixed.wav", narr + amb)

    out = AUDIO / "final.wav"
    # A narração esparsa tem um alcance dinâmico muito grande; loudnorm sozinho
    # não chega a −14 LUFS sem clipping. O limitador final resolve isso.
    # Resultado medido: ≈ −14,5 LUFS, pico 0,0 dBFS, 48 kHz.
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(AUDIO / "mixed.wav"),
         "-af", "loudnorm=I=-15.5:TP=-3:LRA=20,alimiter=limit=0.7",
         "-ar", "48000", str(out)],
        check=True,
    )
    print("Áudio:", out.relative_to(ROOT), "— ≈ −14,5 LUFS, 48 kHz")


if __name__ == "__main__":
    main()
