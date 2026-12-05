"""Banda sonora electrónica estilo demoscene suave e melódica para TermoLLM v8.4 (44.1 kHz estéreo)."""

from __future__ import annotations

import hashlib
import math
import wave
from pathlib import Path

import numpy as np

SR = 44100
BPM = 108.0  # Pulso demoscene fluido e confortável (1 beat = 0.5556 s)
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
             amp: float = 0.062, fade: float = 1.6, warm: float = 0.40) -> None:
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
            lfo = 1.0 + 0.16 * np.sin(2.0 * math.pi * (0.07 + 0.017 * k) * t + ch * 1.1 + k)
            ph = 0.6 * k + ch * 0.9
            w = 1.0 / (1.0 + 0.35 * k)
            acc += w * lfo * (
                np.sin(2.0 * math.pi * fc * t + ph)
                + warm * 0.22 * np.sin(4.0 * math.pi * fc * t + ph * 1.3)
            )
        buf[ch, i0:i1] += scale * env * acc


def _add_bass(buf: np.ndarray, t0: float, freq: float, dur: float = 0.28,
              amp: float = 0.135, bright: float = 0.95) -> None:
    """Baixo sintético melódico redondo tipo Juno/demoscene."""
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.007)) * np.exp(-t / max(0.05, dur * 0.48))
    h_env = np.exp(-t / 0.085) * bright
    ph = 2.0 * math.pi * freq * t
    sig = amp * env * (
        0.74 * np.sin(ph)
        + 0.26 * np.sin(2.0 * ph) * (0.4 + 0.6 * h_env)
        + 0.12 * np.sin(3.0 * ph) * h_env
    )
    _mix(buf, int(t0 * SR), sig, pan=0.0)


def _add_lead_pluck(buf: np.ndarray, t0: float, freq: float, dur: float = 0.42,
                    amp: float = 0.065, pan: float = 0.0, fm_idx: float = 0.45, attack: float = 0.008) -> None:
    """Arpejo / pluck electrónico estilo demoscene suave."""
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / attack)) * np.exp(-t / max(0.05, dur * 0.34))
    mod = fm_idx * np.exp(-t / 0.10) * np.sin(2.0 * math.pi * freq * 2.0 * t)
    sig = amp * env * (
        0.76 * np.sin(2.0 * math.pi * freq * t + mod)
        + 0.24 * np.sin(2.0 * math.pi * freq * 2.0 * t) * np.exp(-t / 0.11)
    )
    _mix(buf, int(t0 * SR), sig, pan=pan)


def _add_warm_pulse(buf: np.ndarray, t0: float, amp: float = 0.18, pitch_top: float = 115.0) -> None:
    if amp <= 0.001:
        return
    n = int(0.26 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f_inst = 43.0 + (pitch_top - 43.0) * np.exp(-t / 0.028)
    phase = 2.0 * math.pi * np.cumsum(f_inst) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / 0.095)
    sig = amp * env * np.tanh(1.3 * np.sin(phase))
    _mix(buf, int(t0 * SR), sig, pan=0.0)


def _add_brush(buf: np.ndarray, t0: float, rng: np.random.Generator,
               amp: float = 0.032, dur: float = 0.075, pan: float = 0.0) -> None:
    if amp <= 0.001:
        return
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    lp = np.convolve(nz, np.ones(5, dtype=np.float32) / 5.0, mode="same")
    bp = lp - np.convolve(lp, np.ones(24, dtype=np.float32) / 24.0, mode="same")
    env = (1.0 - np.exp(-t / 0.005)) * np.exp(-t / (dur * 0.32))
    _mix(buf, int(t0 * SR), amp * env * bp, pan=pan)


def _add_tick(buf: np.ndarray, t0: float, freq: float = 1950.0,
              amp: float = 0.055, pan: float = 0.0) -> None:
    if amp <= 0.001:
        return
    n = int(0.045 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0015)) * np.exp(-t / 0.008)
    sig = amp * env * (0.7 * np.sin(2.0 * math.pi * freq * t) + 0.3 * np.sin(2.0 * math.pi * freq * 1.5 * t))
    _mix(buf, int(t0 * SR), sig, pan=pan)


def _add_steam_burst(buf: np.ndarray, t0: float, rng: np.random.Generator,
                     amp: float = 0.050, dur: float = 0.25, pan: float = 0.0) -> None:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    nz = np.convolve(nz, np.ones(18, dtype=np.float32) / 18.0, mode="same")
    env = (1.0 - np.exp(-t / 0.02)) * np.exp(-t / 0.075)
    _mix(buf, int(t0 * SR), amp * env * nz, pan=pan)


def _diffuse_room(x: np.ndarray) -> np.ndarray:
    out = x.copy()
    taps = [(0.035, 0.22, 0.19), (0.068, 0.15, 0.17), (0.118, 0.11, 0.12)]
    for dt, g_same, g_cross in taps:
        d = int(dt * SR)
        if d >= out.shape[1]:
            continue
        out[0, d:] += g_same * x[0, :-d] + g_cross * x[1, :-d]
        out[1, d:] += g_same * x[1, :-d] + g_cross * x[0, :-d]
    return out


def build_soundtrack(timeline: list[dict], total_dur: float, seed: int = 20261207) -> np.ndarray:
    """Música electrónica melódica estilo demoscene suave, sem ruídos ambientes nem contratempos."""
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
        "SC06_arquitectura": [73.42, 110.00, 146.83, 220.00, 293.66],  # D5/A
        "SC07_newton":       [87.31, 130.81, 174.61, 261.63, 329.63],  # Fmaj7
        "SC08_instrumentos": [65.41, 130.81, 196.00, 261.63, 392.00],  # C5 open
        "SC09_tempo":        [98.00, 146.83, 220.00, 293.66],          # Gsus2
        "SC10_trabalho":     [55.00, 110.00, 164.81, 220.00, 261.63],  # Am7
        "SC11_homem_maquina":[73.42, 110.00, 146.83, 174.61, 261.63],  # Dm7
        "SC12_vapor":        [49.00, 73.42, 110.00, 146.83, 233.08],   # Gm/D
        "SC13_lazare":       [58.27, 87.31, 130.81, 174.61],           # Bbmaj7
        "SC14_sadi":         [65.41, 98.00, 146.83, 220.00],           # C6
        "SC15_leis":         [55.00, 82.41, 130.81, 164.81],           # Am
        "SC16_boltzmann":    [73.42, 110.00, 164.81, 220.00, 293.66],  # D Dorian
        "SC17_sec20":        [58.27, 116.54, 174.61, 261.63, 349.23],  # Bbadd9
        "SC18_informacao":   [65.41, 130.81, 196.00, 246.94, 329.63],  # Cmaj7
        "SC19_inteligencia": [73.42, 110.00, 164.81, 220.00, 277.18],  # D9/A
        "SC20_fecho":        [55.00, 82.41, 110.00, 164.81, 261.63],   # Am9
        "SC21_outro":        [73.42, 110.00, 146.83, 220.00],          # Dm
    }

    # Escala D Dórico + motivos arpejados demoscene melódicos
    SCALE = [293.66, 329.63, 349.23, 392.00, 440.00, 493.88, 523.25, 587.33]
    ARP_MOTIF = [0, 2, 4, 7, 4, 2, 5, 4]  # contorno lírico ascendente-descendente em 8as

    for idx, sc in enumerate(timeline):
        sid = sc["id"]
        s0, s1, dur = sc["start"], sc["end"], sc["dur"]
        chord = CHORDS.get(sid, [73.42, 110.0, 164.81, 220.0])
        warm = 0.58 if sid in ("SC12_vapor", "SC13_lazare", "SC17_sec20") else 0.36
        pad_amp = 0.056 if idx not in (0, 20) else 0.068

        if sid == "SC13_lazare":
            _add_pad(amb_bus, max(0.0, s0 - 0.6), s0 + 23.2, chord, amp=pad_amp, fade=2.0, warm=warm)
        else:
            _add_pad(amb_bus, max(0.0, s0 - 1.0), min(total_dur, s1 + 1.0), chord,
                     amp=pad_amp, fade=1.8, warm=warm)

        if sid == "SC20_fecho":
            for bi, (bt0, _, _) in enumerate(sc.get("beats", [])):
                if bi >= 1:
                    _add_lead_pluck(amb_bus, s0 + bt0, [440.0, 493.88, 587.33][bi - 1],
                                    dur=3.0, amp=0.072, pan=0.0, fm_idx=0.22, attack=0.03)

        # ── SC13 Lazare Carnot (28.5s): desgaste -> ritardando até silêncio em 23.2s ("e todas param.") ──
        if sid == "SC13_lazare":
            t = s0
            step_idx = 0
            bass_root = chord[0]
            while t < s0 + 23.2:
                loc = t - s0
                if loc < 18.6:
                    wear_damp = math.exp(-max(0.0, loc - 10.2) / 4.2)
                    if step_idx % 8 == 0:
                        _add_warm_pulse(dry, t, amp=0.17 * (0.55 + 0.45 * wear_damp))
                    if step_idx % 4 == 0:
                        _add_bass(dry, t, bass_root, dur=0.26, amp=0.125, bright=1.1 * wear_damp)
                    if 10.2 <= loc < 18.6 and step_idx % 4 == 2:
                        _add_tick(dry, t, freq=1550.0 + 550.0 * wear_damp, amp=0.055 * wear_damp,
                                  pan=0.20 * math.sin(step_idx))
                    t += STEP_16
                else:
                    # 18.6..23.2s: RITARDANDO DAS ENGRENAGENS ATÉ PARAR EM ABSOLUTO
                    u = clamp01_f((loc - 18.6) / 4.6)
                    intensity = (1.0 - u) ** 1.75
                    pitch_drop = 1.0 - 0.38 * u
                    _add_tick(dry, t, freq=1350.0 * pitch_drop, amp=0.095 * intensity, pan=0.0)
                    if step_idx % 2 == 0:
                        _add_bass(dry, t, bass_root * (1.0 - 0.09 * u), dur=0.32, amp=0.13 * intensity, bright=intensity)
                    if u < 0.85:
                        _add_warm_pulse(dry, t, amp=0.16 * intensity)
                    t += STEP_16 * (1.2 + 3.8 * (u ** 1.8))
                step_idx += 1
            ia = max(0, int((s0 + 22.5) * SR))
            ib = min(n_samples, int((s0 + 23.8) * SR))
            if ib > ia:
                amb_bus[:, ia:ib] *= np.linspace(1.0, 0.0, ib - ia, dtype=np.float32) ** 2.0
            ic = min(n_samples, int(s1 * SR))
            if ic > ib:
                amb_bus[:, ib:ic] *= 0.0
            continue

        # ── SC21 Outro (16.0s): batimento cardíaco sincronizado com clock CPU à razão exacta do BPM ──
        if sid == "SC21_outro":
            t = s0
            step_idx = 0
            while t < s1 - 0.15:
                # 1 ciclo cardíaco ("lub-dub") a cada 2 beats (STEP_16 * 8 = 1.111s = 54 BPM calmo)
                sub = step_idx % 8
                if sub == 0:  # LUB
                    _add_warm_pulse(dry, t, amp=0.15, pitch_top=82.0)
                    _add_lead_pluck(amb_bus, t, 440.0, dur=0.55, amp=0.040, fm_idx=0.25)
                elif sub == 2:  # DUB (ligeiramente mais curto e agudo, típico ritmo cardíaco real)
                    _add_warm_pulse(dry, t, amp=0.105, pitch_top=96.0)
                elif sub == 4:  # eco leve da oitava
                    _add_lead_pluck(amb_bus, t, 293.66, dur=0.75, amp=0.036, fm_idx=0.20)
                t += STEP_16
                step_idx += 1
            i0, i1 = int((s1 - 4.0) * SR), min(n_samples, int(s1 * SR))
            if i1 > i0:
                tail = np.linspace(1.0, 0.0, i1 - i0, dtype=np.float32) ** 1.5
                dry[:, i0:i1] *= tail
                amb_bus[:, i0:i1] *= tail
            continue

        # ── Sequenciador melódico demoscene (cenas 1–20) na grelha exacta de 108 BPM ──
        t = s0
        step_idx = 0
        bass_root = chord[0]
        while t < s1 - 0.05:
            loc = t - s0
            if sid == "SC01_intro":
                if step_idx % 4 == 0:
                    f_m = SCALE[ARP_MOTIF[(step_idx // 4) % len(ARP_MOTIF)]]
                    _add_lead_pluck(amb_bus, t, f_m, dur=0.85, amp=0.055, pan=0.25 * math.sin(step_idx * 0.25))
                if step_idx % 8 == 0:
                    _add_bass(dry, t, bass_root, dur=0.45, amp=0.10, bright=0.6)

            elif sid in ("SC02_inicio", "SC03_vida"):
                # Pulso demoscene espacial limpo em 8as melódicas
                stage_u = clamp01_f(loc / dur)
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.12, pitch_top=90.0)
                    _add_bass(dry, t, bass_root, dur=0.50, amp=0.11, bright=0.6 + 0.5 * stage_u)
                if step_idx % 4 == 0:
                    f_m = SCALE[ARP_MOTIF[(step_idx // 4 + idx) % len(ARP_MOTIF)]] * (1.0 if stage_u < 0.7 else 1.5)
                    _add_lead_pluck(amb_bus, t, f_m, dur=0.62, amp=0.048, pan=0.35 * math.sin(step_idx * 0.3))

            elif sid in ("SC04_natureza", "SC05_escrita", "SC06_arquitectura"):
                # Demoscene melódica e electrónica suave (ZERO ruído de fogo!) — pulso 4/4 limpo + arpejo contínuo em 8as
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.16, pitch_top=104.0)
                if step_idx % 8 == 4:
                    _add_brush(dry, t, rng, amp=0.026, dur=0.07, pan=0.05)
                if step_idx % 4 == 0:
                    b_mul = 1.0 if (step_idx // 4) % 4 != 3 else 1.5
                    _add_bass(dry, t, bass_root * b_mul, dur=0.32, amp=0.12, bright=0.88)
                if step_idx % 2 == 0:
                    f_arp = SCALE[ARP_MOTIF[(step_idx // 2 + idx) % len(ARP_MOTIF)]]
                    _add_lead_pluck(amb_bus, t, f_arp, dur=0.38, amp=0.044,
                                    pan=0.30 * math.sin(step_idx * 0.35), fm_idx=0.40)

            elif sid in ("SC07_newton", "SC08_instrumentos", "SC09_tempo"):
                if step_idx % 4 == 0:
                    _add_tick(dry, t, freq=1900.0 if (step_idx % 8 == 0) else 2400.0,
                              amp=0.048 if sid == "SC09_tempo" else 0.030,
                              pan=0.25 if (step_idx % 8 == 0) else -0.25)
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.15, pitch_top=100.0)
                if step_idx % 4 == 0:
                    _add_bass(dry, t, bass_root, dur=0.34, amp=0.115, bright=0.85)
                if step_idx % 2 == 0:
                    f_m = SCALE[ARP_MOTIF[(step_idx // 2 + idx) % len(ARP_MOTIF)]] * 1.5
                    _add_lead_pluck(amb_bus, t, f_m, dur=0.36, amp=0.044,
                                    pan=0.32 * math.cos(step_idx * 0.3), fm_idx=0.45)

            elif sid in ("SC10_trabalho", "SC11_homem_maquina"):
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.175, pitch_top=112.0)
                if step_idx % 8 == 4:
                    _add_brush(dry, t, rng, amp=0.032, dur=0.075, pan=0.08)
                if step_idx % 4 == 0:
                    _add_bass(dry, t, bass_root * (1.0 if step_idx % 16 != 12 else 1.5),
                              dur=0.28, amp=0.13, bright=1.0)
                if step_idx % 2 == 0 and not (sid == "SC11_homem_maquina" and loc > 21.4):
                    f_c = SCALE[ARP_MOTIF[(step_idx // 2) % len(ARP_MOTIF)]] * (2.0 if sid == "SC11_homem_maquina" else 1.5)
                    _add_lead_pluck(amb_bus, t, f_c, dur=0.32, amp=0.045,
                                    pan=0.32 * math.sin(step_idx * 0.4), fm_idx=0.55)

            elif sid in ("SC12_vapor", "SC14_sadi"):
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.175, pitch_top=108.0)
                    _add_bass(dry, t, bass_root, dur=0.40, amp=0.135, bright=1.0)
                if sid == "SC12_vapor" and step_idx % 8 == 4:
                    _add_steam_burst(dry, t, rng, amp=0.048, dur=0.24, pan=-0.16)
                elif sid == "SC14_sadi" and step_idx % 8 == 4:
                    _add_brush(dry, t, rng, amp=0.024, dur=0.07)
                if step_idx % 4 == 0:
                    _add_lead_pluck(amb_bus, t, chord[(step_idx // 4) % len(chord)] * 2.0,
                                    dur=0.55, amp=0.046, pan=0.2 * math.sin(step_idx * 0.3), fm_idx=0.4)

            elif sid == "SC15_leis":
                cool_env = clamp01_f(1.0 - max(0.0, loc - 21.0) / 14.5)
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.155 * cool_env)
                    _add_bass(dry, t, bass_root, dur=0.40, amp=0.12 * (0.35 + 0.65 * cool_env), bright=0.8 * cool_env)
                if step_idx % 4 == 0:
                    _add_lead_pluck(amb_bus, t, chord[(step_idx // 4) % len(chord)] * 2.0,
                                    dur=0.65, amp=0.042 * cool_env, fm_idx=0.4 * cool_env)

            elif sid == "SC16_boltzmann":
                if loc < 12.0:
                    prob = 0.38 if loc < 2.4 else 0.78
                    if rng.random() < prob:
                        f_drop = SCALE[int(rng.integers(0, len(SCALE)))] * (1.0 if rng.random() < 0.6 else 2.0)
                        _add_lead_pluck(amb_bus, t, f_drop, dur=0.40, amp=0.038,
                                        pan=float(rng.uniform(-0.55, 0.55)), fm_idx=0.45, attack=0.012)
                else:
                    if step_idx % 8 == 0:
                        _add_warm_pulse(dry, t, amp=0.14)
                        _add_bass(dry, t, bass_root, dur=0.48, amp=0.125, bright=0.8)
                    if step_idx % 4 == 0:
                        _add_lead_pluck(amb_bus, t, SCALE[ARP_MOTIF[(step_idx // 4) % len(ARP_MOTIF)]],
                                        dur=0.55, amp=0.042)

            elif sid in ("SC17_sec20", "SC18_informacao", "SC19_inteligencia"):
                if step_idx % 8 == 0:
                    _add_warm_pulse(dry, t, amp=0.185, pitch_top=116.0)
                if step_idx % 8 == 4:
                    _add_brush(dry, t, rng, amp=0.036, dur=0.08, pan=0.08)
                if step_idx % 2 == 0:
                    _add_bass(dry, t, bass_root * (1.0 if (step_idx // 2) % 4 != 3 else 1.5),
                              dur=0.22, amp=0.12 if step_idx % 4 == 0 else 0.085, bright=1.15)
                if step_idx % 2 == 0:
                    arp_f = SCALE[ARP_MOTIF[(step_idx // 2 + idx) % len(ARP_MOTIF)]] * (2.0 if sid == "SC18_informacao" else 1.5)
                    _add_lead_pluck(amb_bus, t, arp_f, dur=0.34, amp=0.048,
                                    pan=0.38 * math.sin(step_idx * 0.35), fm_idx=0.55)
                if sid == "SC18_informacao" and 23.6 <= loc <= 24.8 and step_idx % 2 == 0:
                    _add_lead_pluck(amb_bus, t, 880.0 / (1.0 + 0.55 * (loc - 23.6)), dur=0.55, amp=0.070, fm_idx=0.8)

            elif sid == "SC20_fecho":
                if loc < 13.4 and step_idx % 4 == 0:
                    _add_lead_pluck(amb_bus, t, SCALE[ARP_MOTIF[(step_idx // 4) % len(ARP_MOTIF)]],
                                    dur=0.75, amp=0.042, pan=0.2 * math.sin(step_idx * 0.3))
                if step_idx % 16 == 0 and loc < 13.4:
                    _add_bass(dry, t, bass_root, dur=0.85, amp=0.095, bright=0.45)

            t += STEP_16
            step_idx += 1

    wet_amb = _diffuse_room(amb_bus)
    mix = dry + wet_amb

    rms_all = math.sqrt(float(np.mean(mix ** 2)) + 1e-12)
    target_rms = 0.165
    gain = target_rms / rms_all
    mix = np.tanh(mix * gain) * 0.90
    return mix.T.astype(np.float32)


def get_or_build_soundtrack(timeline: list[dict], total_dur: float,
                            cache_dir: Path) -> tuple[np.ndarray, Path]:
    sig = "|".join(f"{s['id']}:{s['dur']}" for s in timeline) + "|v8.4"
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
