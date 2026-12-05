"""Banda sonora electrónica textural e narrativa sincronizada para TermoLLM v8.3 (44.1 kHz estéreo)."""

from __future__ import annotations

import hashlib
import math
import wave
from pathlib import Path

import numpy as np

SR = 44100
BPM = 104.0  # Pulso ligeiramente mais calmo (~0.577s/beat) para leitura contemplativa
STEP_16 = 60.0 / BPM / 4.0
STEP_8 = STEP_16 * 2.0
BEAT = STEP_16 * 4.0


def clamp01_f(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _pan_gains(pan: float) -> tuple[float, float]:
    p = max(-1.0, min(1.0, pan))
    return math.sqrt(0.5 * (1.0 - p)), math.sqrt(0.5 * (1.0 + p))


def _mix(buf: np.ndarray, i0: int, mono: np.ndarray, pan: float = 0.0) -> None:
    if i0 >= buf.shape[1]:
        return
    if i0 < 0:
        mono = mono[-i0:]
        i0 = 0
    n = min(len(mono), buf.shape[1] - i0)
    if n <= 0:
        return
    gL, gR = _pan_gains(pan)
    buf[0, i0 : i0 + n] += mono[:n] * gL
    buf[1, i0 : i0 + n] += mono[:n] * gR


def _add_pad(buf: np.ndarray, t0: float, t1: float, freqs: list[float],
             amp: float = 0.085, fade: float = 2.0, warm: float = 0.42) -> None:
    i0 = max(0, int(t0 * SR))
    i1 = min(buf.shape[1], int(t1 * SR))
    n = i1 - i0
    if n <= 64:
        return
    t = np.arange(n, dtype=np.float32) / SR
    env = np.ones(n, dtype=np.float32)
    nf = min(int(fade * SR), n // 2)
    if nf > 0:
        r = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, nf, dtype=np.float32))
        env[:nf] *= r
        env[-nf:] *= r[::-1]
    scale = amp / max(1.0, math.sqrt(len(freqs)))
    for ch in range(2):
        det = 1.0 + (0.0020 if ch == 0 else -0.0020)
        acc = np.zeros(n, dtype=np.float32)
        for k, f in enumerate(freqs):
            fc = f * det
            lfo = 1.0 + 0.18 * np.sin(2.0 * math.pi * (0.06 + 0.017 * k) * t + ch * 1.1 + k)
            ph = 0.6 * k + ch * 0.9
            w = 1.0 / (1.0 + 0.35 * k)
            acc += w * lfo * (
                np.sin(2.0 * math.pi * fc * t + ph)
                + warm * 0.20 * np.sin(4.0 * math.pi * fc * t + ph * 1.3)
                + warm * 0.07 * np.sin(6.0 * math.pi * fc * t + ph * 2.0)
            )
        buf[ch, i0:i1] += scale * env * acc


def _add_bass(buf: np.ndarray, t0: float, freq: float, dur: float = 0.32,
              amp: float = 0.13, bright: float = 0.85) -> None:
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.010)) * np.exp(-t / max(0.06, dur * 0.52))
    h_env = np.exp(-t / 0.09) * bright
    ph = 2.0 * math.pi * freq * t
    sig = amp * env * (
        0.78 * np.sin(ph)
        + 0.22 * np.sin(2.0 * ph) * (0.35 + 0.65 * h_env)
        + 0.10 * np.sin(3.0 * ph) * h_env
    )
    _mix(buf, int(t0 * SR), sig, pan=0.0)


def _add_chime(buf: np.ndarray, t0: float, freq: float, dur: float = 0.9,
               amp: float = 0.065, pan: float = 0.0, fm_idx: float = 0.35, attack: float = 0.018) -> None:
    """Nota harmónica suave (ataque macio, sem percussividade áspera)."""
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / attack)) * np.exp(-t / max(0.06, dur * 0.36))
    mod = fm_idx * np.exp(-t / 0.12) * np.sin(2.0 * math.pi * freq * 2.0 * t)
    sig = amp * env * (
        0.84 * np.sin(2.0 * math.pi * freq * t + mod)
        + 0.16 * np.sin(2.0 * math.pi * freq * 2.0 * t) * np.exp(-t / 0.10)
    )
    _mix(buf, int(t0 * SR), sig, pan=pan)


def _add_warm_pulse(buf: np.ndarray, t0: float, amp: float = 0.17, pitch_top: float = 110.0) -> None:
    """Pulso grave redondo (estilo bombo analógico filtrado / tambor de pele)."""
    if amp <= 0.001:
        return
    n = int(0.30 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f_inst = 42.0 + (pitch_top - 42.0) * np.exp(-t / 0.032)
    phase = 2.0 * math.pi * np.cumsum(f_inst) / SR
    env = (1.0 - np.exp(-t / 0.006)) * np.exp(-t / 0.11)
    sig = amp * env * np.tanh(1.25 * np.sin(phase))
    _mix(buf, int(t0 * SR), sig, pan=0.0)


def _add_brush(buf: np.ndarray, t0: float, rng: np.random.Generator,
               amp: float = 0.032, dur: float = 0.09, pan: float = 0.0) -> None:
    """Escova filtrada suave para tempos 2 e 4 (nunca estalidos agudos)."""
    if amp <= 0.001:
        return
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    # Passa-banda suave (média móvel reduz agudos ásperos + subtrai DC)
    lp = np.convolve(nz, np.ones(6, dtype=np.float32) / 6.0, mode="same")
    bp = lp - np.convolve(lp, np.ones(28, dtype=np.float32) / 28.0, mode="same")
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / (dur * 0.34))
    _mix(buf, int(t0 * SR), amp * env * bp, pan=pan)


def _add_tick(buf: np.ndarray, t0: float, freq: float = 1900.0,
              amp: float = 0.055, pan: float = 0.0) -> None:
    if amp <= 0.001:
        return
    n = int(0.045 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0015)) * np.exp(-t / 0.008)
    sig = amp * env * (0.7 * np.sin(2.0 * math.pi * freq * t) + 0.3 * np.sin(2.0 * math.pi * freq * 1.5 * t))
    _mix(buf, int(t0 * SR), sig, pan=pan)


def _add_texture_breath(buf: np.ndarray, t0: float, dur: float, rng: np.random.Generator,
                        amp: float = 0.025, cutoff_samples: int = 40, pan: float = 0.0) -> None:
    """Textura contínua filtrada (brisa / fogo distante / ambiente) com envelope de respiração."""
    i0 = max(0, int(t0 * SR))
    n = min(int(dur * SR), buf.shape[1] - i0)
    if n <= 128:
        return
    nz = rng.standard_normal(n).astype(np.float32)
    k = max(4, cutoff_samples)
    soft = np.convolve(nz, np.ones(k, dtype=np.float32) / k, mode="same")
    env = 0.5 - 0.5 * np.cos(np.linspace(0, 2.0 * math.pi, n, dtype=np.float32))
    _mix(buf, i0, amp * env * soft, pan=pan)


def _add_steam_burst(buf: np.ndarray, t0: float, rng: np.random.Generator,
                     amp: float = 0.055, dur: float = 0.30, pan: float = 0.0) -> None:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    nz = np.convolve(nz, np.ones(20, dtype=np.float32) / 20.0, mode="same")
    env = (1.0 - np.exp(-t / 0.022)) * np.exp(-t / 0.085)
    _mix(buf, int(t0 * SR), amp * env * nz, pan=pan)


def _diffuse_room(x: np.ndarray) -> np.ndarray:
    """Cauda espacial difusa (reflexões de sala sem ecos rítmicos desencontrados)."""
    out = x.copy()
    taps = [(0.037, 0.24, 0.21), (0.071, 0.16, 0.19), (0.123, 0.13, 0.14), (0.191, 0.09, 0.10)]
    for dt, g_same, g_cross in taps:
        d = int(dt * SR)
        if d >= out.shape[1]:
            continue
        out[0, d:] += g_same * x[0, :-d] + g_cross * x[1, :-d]
        out[1, d:] += g_same * x[1, :-d] + g_cross * x[0, :-d]
    return out


def build_soundtrack(timeline: list[dict], total_dur: float, seed: int = 20261206) -> np.ndarray:
    """Sintetiza banda sonora textural e coerente alinhada às 21 cenas sem contratempos bruscos."""
    rng = np.random.default_rng(seed)
    n_samples = int(math.ceil((total_dur + 0.5) * SR))
    dry = np.zeros((2, n_samples), dtype=np.float32)
    amb_bus = np.zeros((2, n_samples), dtype=np.float32)

    CHORDS = {
        "SC01_intro":        [73.42, 110.00, 146.83, 220.00, 329.63],  # Dm9
        "SC02_inicio":       [73.42, 110.00, 164.81, 174.61, 261.63],  # Dm7
        "SC03_vida":         [87.31, 130.81, 196.00, 220.00, 329.63],  # Fmaj9
        "SC04_natureza":     [65.41, 98.00, 146.83, 196.00],           # Csus2
        "SC05_escrita":      [82.41, 123.47, 164.81, 246.94, 293.66],  # Em7
        "SC06_arquitectura": [73.42, 110.00, 146.83, 220.00, 293.66],  # D5/A -> Vitrúvio F# dorian lift
        "SC07_newton":       [87.31, 130.81, 174.61, 261.63, 329.63],  # Fmaj7
        "SC08_instrumentos": [65.41, 130.81, 196.00, 261.63, 392.00],  # C5 open
        "SC09_tempo":        [98.00, 146.83, 220.00, 293.66],          # Gsus2
        "SC10_trabalho":     [55.00, 110.00, 164.81, 220.00, 261.63],  # Am7
        "SC11_homem_maquina":[73.42, 110.00, 146.83, 174.61, 261.63],  # Dm7
        "SC12_vapor":        [49.00, 73.42, 110.00, 146.83, 233.08],   # Gm/D
        "SC13_lazare":       [58.27, 87.31, 130.81, 174.61],           # Bbmaj7
        "SC14_sadi":         [65.41, 98.00, 146.83, 220.00],           # C6
        "SC15_leis":         [55.00, 82.41, 130.81, 164.81],           # Am -> arrefece
        "SC16_boltzmann":    [73.42, 110.00, 164.81, 220.00, 293.66],  # D Dorian
        "SC17_sec20":        [58.27, 116.54, 174.61, 261.63, 349.23],  # Bbadd9
        "SC18_informacao":   [65.41, 130.81, 196.00, 246.94, 329.63],  # Cmaj7
        "SC19_inteligencia": [73.42, 110.00, 164.81, 220.00, 277.18],  # D9/A
        "SC20_fecho":        [55.00, 82.41, 110.00, 164.81, 261.63],   # Am9
        "SC21_outro":        [73.42, 110.00, 146.83, 220.00],          # Dm
    }

    SCALE = [293.66, 329.63, 349.23, 392.00, 440.00, 493.88, 523.25, 587.33]

    for idx, sc in enumerate(timeline):
        sid = sc["id"]
        s0, s1, dur = sc["start"], sc["end"], sc["dur"]
        chord = CHORDS.get(sid, [73.42, 110.0, 164.81, 220.0])
        warm = 0.65 if sid in ("SC12_vapor", "SC13_lazare", "SC17_sec20") else 0.40
        pad_amp = 0.080 if idx not in (0, 20) else 0.090

        if sid == "SC13_lazare":
            _add_pad(amb_bus, max(0.0, s0 - 0.8), s0 + 33.2, chord, amp=pad_amp, fade=2.4, warm=warm)
        else:
            _add_pad(amb_bus, max(0.0, s0 - 1.2), min(total_dur, s1 + 1.2), chord,
                     amp=pad_amp, fade=2.2, warm=warm)

        # Textura atmosférica macia em cenas naturais/térmicas
        if sid in ("SC02_inicio", "SC03_vida"):
            _add_texture_breath(amb_bus, s0 + 1.0, dur - 2.0, rng, amp=0.014, cutoff_samples=64, pan=0.0)
        elif sid == "SC04_natureza":
            # Brisa e crepitar grave de fogueira ao longo da cena (textura orgânica, zero tambor duro)
            for k in range(3):
                _add_texture_breath(amb_bus, s0 + 2.0 + k * 7.5, 7.0, rng, amp=0.022, cutoff_samples=26,
                                    pan=0.3 * math.sin(k))
        elif sid == "SC06_arquitectura":
            # Sobreposição modal quente quando entra o Homem de Vitrúvio (5.8..14.6s)
            _add_pad(amb_bus, s0 + 5.8, s0 + 14.8, [146.83, 220.0, 277.18, 369.99], amp=0.045, fade=2.0, warm=0.3)

        # Acentos harmónicos macios alinhados às transições principais (sem clangs bruscos)
        for bi, (bt0, _, _) in enumerate(sc.get("beats", [])):
            bt_abs = s0 + bt0
            if sid == "SC20_fecho" and bi >= 1:
                _add_chime(amb_bus, bt_abs, [440.0, 493.88, 587.33][bi - 1],
                           dur=3.4, amp=0.075, pan=0.0, fm_idx=0.22, attack=0.04)
            elif bi > 0 and sid != "SC13_lazare":
                _add_chime(amb_bus, bt_abs, chord[-1] * 2.0, dur=2.0, amp=0.036,
                           pan=0.18 if bi % 2 else -0.18, fm_idx=0.25, attack=0.06)

        # ── SC13 Lazare Carnot: desgaste progressivo -> ritardando até silêncio em 33.2s ("e todas param.") ──
        if sid == "SC13_lazare":
            t = s0
            step_idx = 0
            bass_root = chord[0]
            while t < s0 + 33.2:
                loc = t - s0
                if loc < 26.8:
                    wear_damp = math.exp(-max(0.0, loc - 14.4) / 5.5)
                    if step_idx % 8 == 0:
                        _add_warm_pulse(dry, t, amp=0.17 * (0.55 + 0.45 * wear_damp))
                    if step_idx % 4 == 0:
                        _add_bass(dry, t, bass_root, dur=0.28, amp=0.125, bright=1.1 * wear_damp)
                    if 14.4 <= loc < 26.8 and step_idx % 4 == 2:
                        _add_tick(dry, t, freq=1550.0 + 550.0 * wear_damp, amp=0.055 * wear_damp,
                                  pan=0.22 * math.sin(step_idx))
                    t += STEP_16
                else:
                    # 26.8..33.2s: RITARDANDO DAS ENGRENAGENS ATÉ PARAR EM ABSOLUTO
                    u = clamp01_f((loc - 26.8) / 6.4)
                    intensity = (1.0 - u) ** 1.75
                    pitch_drop = 1.0 - 0.38 * u
                    _add_tick(dry, t, freq=1350.0 * pitch_drop, amp=0.095 * intensity, pan=0.0)
                    if step_idx % 2 == 0:
                        _add_bass(dry, t, bass_root * (1.0 - 0.09 * u), dur=0.34, amp=0.13 * intensity, bright=intensity)
                    if u < 0.86:
                        _add_warm_pulse(dry, t, amp=0.16 * intensity)
                    t += STEP_16 * (1.25 + 4.0 * (u ** 1.85))
                step_idx += 1
            ia = max(0, int((s0 + 32.4) * SR))
            ib = min(n_samples, int((s0 + 33.8) * SR))
            if ib > ia:
                amb_bus[:, ia:ib] *= np.linspace(1.0, 0.0, ib - ia, dtype=np.float32) ** 2.0
            ic = min(n_samples, int(s1 * SR))
            if ic > ib:
                amb_bus[:, ib:ic] *= 0.0
            continue

        # Sequenciador fluido alinhado estritamente na grelha métrica (zero contratempos irritantes!)
        t = s0
        step_idx = 0
        bass_root = chord[0]
        while t < s1 - 0.05:
            loc = t - s0
            if sid == "SC01_intro":
                if step_idx % 8 == 0:
                    _add_chime(amb_bus, t, SCALE[(step_idx // 8) % len(SCALE)], dur=2.4, amp=0.052, attack=0.05)

            elif sid == "SC02_inicio":
                if step_idx % 16 == 0:
                    _add_bass(dry, t, bass_root, dur=0.80, amp=0.095, bright=0.45)
                if step_idx % 8 == 0:
                    _add_chime(amb_bus, t, SCALE[(step_idx // 8 * 2) % len(SCALE)],
                               dur=1.8, amp=0.038, pan=0.30 * math.sin(step_idx * 0.25), attack=0.04)

            elif sid == "SC03_vida":
                # Evolução suave por estágios biológicos (sem polirritmia %3!)
                stage_u = clamp01_f(loc / dur)
                if step_idx % 8 == 0:
                    _add_bass(dry, t, bass_root, dur=0.65, amp=0.10, bright=0.45 + 0.65 * stage_u)
                if step_idx % 4 == 0:
                    oct_mul = 1.0 if stage_u < 0.45 else (1.5 if stage_u < 0.80 else 2.0)
                    _add_chime(amb_bus, t, SCALE[(step_idx // 4) % len(SCALE)] * oct_mul,
                               dur=1.1, amp=0.036, pan=0.32 * math.sin(step_idx * 0.3), attack=0.03)

            elif sid in ("SC04_natureza", "SC05_escrita", "SC06_arquitectura"):
                # Textura orgânica e solene: pulso grave no tempo 1 (%16==0), resposta suave no tempo 3 (%16==8)
                # e acordes harmónicos quentes sem batidas secas ou contratempos nervosos
                if step_idx % 16 == 0:
                    _add_warm_pulse(dry, t, amp=0.135, pitch_top=86.0)
                    _add_bass(dry, t, bass_root, dur=0.75, amp=0.105, bright=0.55)
                elif step_idx % 16 == 8:
                    _add_warm_pulse(dry, t, amp=0.085, pitch_top=76.0)
                    _add_chime(amb_bus, t, chord[2] * 2.0, dur=1.6, amp=0.040, pan=-0.22, fm_idx=0.2, attack=0.04)
                if sid == "SC05_escrita" and step_idx % 8 == 4:
                    _add_chime(amb_bus, t, chord[-1] * 2.0, dur=1.2, amp=0.030, pan=0.24, fm_idx=0.18, attack=0.03)
                elif sid == "SC06_arquitectura" and step_idx % 8 == 0:
                    f_ring = chord[(step_idx // 8) % len(chord)] * 2.0
                    _add_chime(amb_bus, t, f_ring, dur=1.9, amp=0.038, pan=0.22 * math.cos(step_idx * 0.2), attack=0.05)

            elif sid in ("SC07_newton", "SC08_instrumentos", "SC09_tempo"):
                # Precisão horológica em colcheias/semínimas regulares
                if step_idx % 4 == 0:
                    _add_tick(dry, t, freq=1850.0 if (step_idx % 8 == 0) else 2350.0,
                              amp=0.050 if sid == "SC09_tempo" else 0.032,
                              pan=0.28 if (step_idx % 8 == 0) else -0.28)
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.125, pitch_top=94.0)
                    _add_bass(dry, t, bass_root, dur=0.45, amp=0.105, bright=0.7)
                if step_idx % 4 == 0:
                    _add_chime(amb_bus, t, SCALE[(step_idx // 4 + idx) % len(SCALE)],
                               dur=0.85, amp=0.036, pan=0.25 * math.sin(step_idx * 0.3), attack=0.018)

            elif sid in ("SC10_trabalho", "SC11_homem_maquina"):
                # Fluido e enquadrado no compasso (tempo 1 & 3 pulso, tempo 2 & 4 escova macia, zero síncopas tortas!)
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.16, pitch_top=102.0)
                if step_idx % 8 == 4:
                    _add_brush(dry, t, rng, amp=0.030, dur=0.09, pan=0.08)
                if step_idx % 4 == 0:
                    _add_bass(dry, t, bass_root * (1.5 if step_idx % 16 == 12 else 1.0),
                              dur=0.34, amp=0.12, bright=0.90)
                if sid == "SC10_trabalho" and step_idx % 4 == 2:
                    # Arpejo contínuo regular de 8as suaves (roda mecânica estável)
                    _add_chime(amb_bus, t, chord[(step_idx // 4) % len(chord)] * 2.0,
                               dur=0.55, amp=0.028, pan=0.22 * math.cos(step_idx * 0.4), fm_idx=0.35, attack=0.015)
                elif sid == "SC11_homem_maquina" and loc < 27.2 and step_idx % 2 == 0:
                    # Caixa de música delicada de autómato durante Jaquet-Droz/Anatomia
                    _add_chime(amb_bus, t, SCALE[(step_idx // 2) % len(SCALE)] * 2.0,
                               dur=0.36, amp=0.030, pan=0.30 * math.sin(step_idx * 0.4), fm_idx=0.65, attack=0.008)

            elif sid in ("SC12_vapor", "SC14_sadi"):
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.17, pitch_top=105.0)
                    _add_bass(dry, t, bass_root, dur=0.45, amp=0.13, bright=1.0)
                if sid == "SC12_vapor" and step_idx % 8 == 4:
                    _add_steam_burst(dry, t, rng, amp=0.055, dur=0.30, pan=-0.16)
                if step_idx % 4 == 0:
                    _add_chime(amb_bus, t, chord[(step_idx // 4) % len(chord)] * 2.0,
                               dur=0.80, amp=0.032, attack=0.02)

            elif sid == "SC15_leis":
                cool_env = clamp01_f(1.0 - max(0.0, loc - 31.2) / 22.0)
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.145 * cool_env)
                    _add_bass(dry, t, bass_root, dur=0.45, amp=0.115 * (0.35 + 0.65 * cool_env), bright=0.8 * cool_env)
                if step_idx % 4 == 0:
                    _add_chime(amb_bus, t, chord[(step_idx // 4) % len(chord)] * 2.0,
                               dur=0.95, amp=0.036 * cool_env, fm_idx=0.4 * cool_env, attack=0.025)

            elif sid == "SC16_boltzmann":
                if loc < 16.5:
                    # Gotículas estocásticas cristalinas com ataque suave (não pontiagudas)
                    prob = 0.35 if loc < 2.8 else 0.72
                    if rng.random() < prob:
                        f_drop = SCALE[int(rng.integers(0, len(SCALE)))] * (1.0 if rng.random() < 0.6 else 2.0)
                        _add_chime(amb_bus, t + float(rng.uniform(0.0, 0.06)), f_drop,
                                   dur=0.48, amp=0.030, pan=float(rng.uniform(-0.6, 0.6)), fm_idx=0.45, attack=0.015)
                elif step_idx % 8 == 0:
                    _add_bass(dry, t, bass_root, dur=0.65, amp=0.12, bright=0.7)

            elif sid in ("SC17_sec20", "SC18_informacao", "SC19_inteligencia"):
                # Pulso electrónico moderno limpo (sem saltos ásperos): 1 & 3 pulso, 2 & 4 escova macia, linha 8as ligada
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.175, pitch_top=108.0)
                if step_idx % 8 == 4:
                    _add_brush(dry, t, rng, amp=0.034, dur=0.09, pan=0.1)
                if step_idx % 2 == 0:
                    _add_bass(dry, t, bass_root, dur=0.22, amp=0.11 if step_idx % 4 == 0 else 0.065, bright=1.05)
                if step_idx % 2 == 0:
                    arp_f = SCALE[(step_idx // 2 * 2 + idx) % len(SCALE)] * (1.5 if sid == "SC18_informacao" else 1.0)
                    _add_chime(amb_bus, t, arp_f, dur=0.45, amp=0.034,
                               pan=0.35 * math.sin(step_idx * 0.35), fm_idx=0.45, attack=0.012)
                if sid == "SC18_informacao" and 34.8 <= loc <= 36.2 and step_idx % 2 == 0:
                    _add_chime(amb_bus, t, 880.0 / (1.0 + 0.55 * (loc - 34.8)), dur=0.65, amp=0.065, fm_idx=0.8)

            elif sid == "SC20_fecho":
                if step_idx % 16 == 0 and loc < 20.0:
                    _add_bass(dry, t, bass_root, dur=1.0, amp=0.08, bright=0.32)

            t += STEP_16
            step_idx += 1

        if sid == "SC21_outro":
            i0, i1 = int(s0 * SR), min(n_samples, int(s1 * SR))
            fade_len = i1 - i0
            if fade_len > 0:
                tail = np.linspace(1.0, 0.0, fade_len, dtype=np.float32) ** 1.6
                dry[:, i0:i1] *= tail
                amb_bus[:, i0:i1] *= tail

    wet_amb = _diffuse_room(amb_bus)
    mix = dry + wet_amb

    rms_all = math.sqrt(float(np.mean(mix ** 2)) + 1e-12)
    target_rms = 0.16
    gain = target_rms / rms_all
    mix = np.tanh(mix * gain) * 0.90
    return mix.T.astype(np.float32)


def get_or_build_soundtrack(timeline: list[dict], total_dur: float,
                            cache_dir: Path) -> tuple[np.ndarray, Path]:
    """Gera ou lê do cache local soundtrack_v8.wav se a timeline não mudou."""
    sig = "|".join(f"{s['id']}:{s['dur']}" for s in timeline) + "|v8.3"
    h = hashlib.sha256(sig.encode()).hexdigest()[:12]
    cache_dir.mkdir(parents=True, exist_ok=True)
    wav_path = cache_dir / f"soundtrack_v8_{h}.wav"
    if wav_path.is_file():
        with wave.open(str(wav_path), "rb") as w:
            if w.getnchannels() == 2 and w.getframerate() == SR:
                raw = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
                arr = raw.reshape(-1, 2).astype(np.float32) / 32768.0
                return arr, wav_path

    for old in cache_dir.glob("soundtrack_v8_*.wav"):
        old.unlink(missing_ok=True)

    audio = build_soundtrack(timeline, total_dur)
    pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return audio, wav_path
