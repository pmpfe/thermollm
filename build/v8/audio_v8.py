"""Banda sonora electrónica procedural sincronizada para TermoLLM v8.2 (44.1 kHz estéreo)."""

from __future__ import annotations

import hashlib
import math
import wave
from pathlib import Path

import numpy as np

SR = 44100
BPM = 112.0
STEP_16 = 60.0 / BPM / 4.0  # ~0.1339 s (semicolcheia)
STEP_8 = STEP_16 * 2.0      # ~0.2679 s (colcheia)
BEAT = STEP_16 * 4.0        # ~0.5357 s (semínima)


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
             amp: float = 0.08, fade: float = 1.6, warm: float = 0.45) -> None:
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
        det = 1.0 + (0.0022 if ch == 0 else -0.0022)
        acc = np.zeros(n, dtype=np.float32)
        for k, f in enumerate(freqs):
            fc = f * det
            lfo = 1.0 + 0.22 * np.sin(2.0 * math.pi * (0.07 + 0.019 * k) * t + ch * 1.1 + k)
            ph = 0.6 * k + ch * 0.9
            w = 1.0 / (1.0 + 0.32 * k)
            acc += w * lfo * (
                np.sin(2.0 * math.pi * fc * t + ph)
                + warm * 0.24 * np.sin(4.0 * math.pi * fc * t + ph * 1.4)
                + warm * 0.09 * np.sin(6.0 * math.pi * fc * t + ph * 2.1)
            )
        buf[ch, i0:i1] += scale * env * acc


def _add_bass(buf: np.ndarray, t0: float, freq: float, dur: float = 0.24,
              amp: float = 0.14, bright: float = 1.0) -> None:
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.005)) * np.exp(-t / max(0.05, dur * 0.45))
    h_env = np.exp(-t / 0.07) * bright
    ph = 2.0 * math.pi * freq * t
    sig = amp * env * (
        0.72 * np.sin(ph)
        + 0.28 * np.sin(2.0 * ph) * (0.4 + 0.6 * h_env)
        + 0.14 * np.sin(3.0 * ph) * h_env
    )
    _mix(buf, int(t0 * SR), sig, pan=0.0)


def _add_arp(buf: np.ndarray, t0: float, freq: float, dur: float = 0.35,
             amp: float = 0.07, pan: float = 0.0, fm_idx: float = 0.7) -> None:
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / max(0.04, dur * 0.28))
    mod = fm_idx * np.exp(-t / 0.09) * np.sin(2.0 * math.pi * freq * 2.0 * t)
    sig = amp * env * (
        0.78 * np.sin(2.0 * math.pi * freq * t + mod)
        + 0.22 * np.sin(2.0 * math.pi * freq * 3.0 * t) * np.exp(-t / 0.06)
    )
    _mix(buf, int(t0 * SR), sig, pan=pan)


def _add_kick(buf: np.ndarray, t0: float, amp: float = 0.22) -> None:
    if amp <= 0.001:
        return
    n = int(0.26 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f_inst = 44.0 + 91.0 * np.exp(-t / 0.028)
    phase = 2.0 * math.pi * np.cumsum(f_inst) / SR
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / 0.095)
    sig = amp * env * np.tanh(1.4 * np.sin(phase))
    _mix(buf, int(t0 * SR), sig, pan=0.0)


def _add_hat(buf: np.ndarray, t0: float, rng: np.random.Generator,
             amp: float = 0.045, dur: float = 0.055, pan: float = 0.12) -> None:
    if amp <= 0.001:
        return
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    hp = np.empty_like(noise)
    hp[0] = noise[0]
    hp[1:] = noise[1:] - 0.88 * noise[:-1]
    env = np.exp(-t / (dur * 0.28))
    _mix(buf, int(t0 * SR), amp * env * hp, pan=pan)


def _add_tick(buf: np.ndarray, t0: float, freq: float = 2400.0,
              amp: float = 0.07, pan: float = 0.0) -> None:
    if amp <= 0.001:
        return
    n = int(0.05 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.exp(-t / 0.007)
    sig = amp * env * (0.65 * np.sin(2.0 * math.pi * freq * t) + 0.35 * np.sin(2.0 * math.pi * freq * 1.62 * t))
    _mix(buf, int(t0 * SR), sig, pan=pan)


def _add_riser(buf: np.ndarray, t_end: float, rng: np.random.Generator,
               dur: float = 1.2, amp: float = 0.05) -> None:
    n = int(dur * SR)
    i0 = int((t_end - dur) * SR)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / dur
    f = 110.0 + 330.0 * (u ** 2.2)
    tone = np.sin(2.0 * math.pi * np.cumsum(f) / SR)
    nz = rng.standard_normal(n).astype(np.float32)
    nz = np.convolve(nz, np.ones(18, dtype=np.float32) / 18.0, mode="same")
    env = (u ** 2.4) * np.exp(-np.maximum(0.0, u - 0.94) * 35.0)
    sig = amp * env * (0.45 * tone + 0.55 * nz)
    _mix(buf, i0, sig, pan=0.0)


def _add_steam_burst(buf: np.ndarray, t0: float, rng: np.random.Generator,
                     amp: float = 0.065, dur: float = 0.26, pan: float = 0.0) -> None:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    nz = np.convolve(nz, np.ones(16, dtype=np.float32) / 16.0, mode="same")
    env = (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.065)
    _mix(buf, int(t0 * SR), amp * env * nz, pan=pan)


def _fast_stereo_delay(x: np.ndarray, delay_s: float = 0.268, feedback: float = 0.34) -> np.ndarray:
    d = int(delay_s * SR)
    out = x.copy()
    g = feedback
    shift = d
    for k in range(3):
        if shift >= out.shape[1]:
            break
        out[0, shift:] += g * x[1, :-shift] if k % 2 == 0 else g * x[0, :-shift]
        out[1, shift:] += g * x[0, :-shift] if k % 2 == 0 else g * x[1, :-shift]
        g *= feedback
        shift += d
    return out


def build_soundtrack(timeline: list[dict], total_dur: float, seed: int = 20261205) -> np.ndarray:
    """Sintetiza banda sonora electrónica contínua alinhada às 21 cenas, compassos e ritardando SC13."""
    rng = np.random.default_rng(seed)
    n_samples = int(math.ceil((total_dur + 0.5) * SR))
    dry = np.zeros((2, n_samples), dtype=np.float32)
    fx_bus = np.zeros((2, n_samples), dtype=np.float32)

    CHORDS = {
        "SC01_intro":        [73.42, 110.00, 146.83, 220.00, 329.63],  # Dm9
        "SC02_inicio":       [73.42, 110.00, 164.81, 174.61, 261.63],  # Dm7
        "SC03_vida":         [87.31, 130.81, 196.00, 220.00, 329.63],  # Fmaj9
        "SC04_natureza":     [65.41, 98.00, 146.83, 196.00],           # Csus2/G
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

    SCALE = [293.66, 329.63, 349.23, 392.00, 440.00, 493.88, 523.25, 587.33]

    for idx, sc in enumerate(timeline):
        sid = sc["id"]
        s0, s1, dur = sc["start"], sc["end"], sc["dur"]
        chord = CHORDS.get(sid, [73.42, 110.0, 164.81, 220.0])
        warm = 0.72 if sid in ("SC12_vapor", "SC13_lazare", "SC17_sec20") else 0.42
        pad_amp = 0.072 if idx not in (0, 20) else 0.082

        if sid == "SC13_lazare":
            # O pad acompanha até 21.2s e atenua para silêncio contemplativo em "e todas param."
            _add_pad(dry, max(0.0, s0 - 0.6), s0 + 21.2, chord, amp=pad_amp, fade=2.0, warm=warm)
        else:
            _add_pad(dry, max(0.0, s0 - 0.8), min(total_dur, s1 + 0.8), chord,
                     amp=pad_amp, fade=1.5, warm=warm)

        if 1 <= idx <= 19 and sid != "SC14_sadi":  # evita quebrar o silêncio após SC13
            _add_riser(fx_bus, s0 + 0.05, rng, dur=1.1, amp=0.042)

        for bi, (bt0, _, _) in enumerate(sc.get("beats", [])):
            bt_abs = s0 + bt0
            if sid == "SC20_fecho" and bi >= 1:
                # 3 sinos límpidos exactos nas perguntas finais
                _add_arp(fx_bus, bt_abs, [440.0, 493.88, 587.33][bi - 1], dur=2.6, amp=0.075, pan=0.0, fm_idx=0.25)
            elif bi == 0:
                _add_kick(dry, bt_abs, amp=0.14 if idx > 0 else 0.0)
                _add_arp(fx_bus, bt_abs, chord[-1] * 2.0, dur=1.4, amp=0.052, pan=-0.25, fm_idx=0.4)
            else:
                _add_arp(fx_bus, bt_abs, chord[-2] * 2.0, dur=1.1, amp=0.048, pan=0.25, fm_idx=0.55)

        # SC13 Lazare Carnot: ritmo especial com atrito -> ritardando dramático até parar às 21.2s!
        if sid == "SC13_lazare":
            t = s0
            step_idx = 0
            bass_root = chord[0]
            while t < s0 + 21.2:
                loc = t - s0
                if loc < 16.4:
                    # Activo; entre 8.4s e 16.4s acrescenta faúlhas de atrito que diminuem com desgaste
                    wear_damp = math.exp(-max(0.0, loc - 8.4) / 3.8)
                    if step_idx % 4 == 0:
                        _add_kick(dry, t, amp=0.20 * (0.55 + 0.45 * wear_damp))
                    if step_idx % 2 == 0:
                        _add_bass(dry, t, bass_root, dur=0.22, amp=0.14, bright=1.25 * wear_damp)
                    if 8.4 <= loc < 16.4 and step_idx % 2 == 1:
                        _add_tick(dry, t, freq=1650.0 + 600.0 * wear_damp, amp=0.065 * wear_damp,
                                  pan=0.3 * math.sin(step_idx))
                    t += STEP_16
                else:
                    # 16.4..21.2s: RITARDANDO PROGRESSIVO — engrenagens a abrandar até parar em seco!
                    u = clamp01_f((loc - 16.4) / 4.8)
                    intensity = (1.0 - u) ** 1.65
                    pitch_drop = 1.0 - 0.35 * u
                    _add_tick(dry, t, freq=1400.0 * pitch_drop, amp=0.11 * intensity, pan=0.0)
                    if step_idx % 2 == 0:
                        _add_bass(dry, t, bass_root * (1.0 - 0.08 * u), dur=0.28, amp=0.14 * intensity, bright=intensity)
                    if u < 0.85:
                        _add_kick(dry, t, amp=0.18 * intensity)
                    dt_slow = STEP_16 * (1.0 + 3.6 * (u ** 1.75))
                    t += dt_slow
                step_idx += 1
            # Suaviza a saída de fx_bus entre 20.6 e 22.0s para que "e todas param." seja silêncio real!
            ia = max(0, int((s0 + 20.6) * SR))
            ib = min(n_samples, int((s0 + 22.0) * SR))
            if ib > ia:
                fade = np.linspace(1.0, 0.0, ib - ia, dtype=np.float32) ** 2.0
                fx_bus[:, ia:ib] *= fade
            ic = min(n_samples, int(s1 * SR))
            if ic > ib:
                fx_bus[:, ib:ic] *= 0.0
            continue

        # Demais cenas na grade regular de 112 BPM
        t = s0
        step_idx = 0
        bass_root = chord[0]
        while t < s1 - 0.05:
            loc = t - s0
            if sid == "SC01_intro" and step_idx % 4 == 0:
                _add_arp(fx_bus, t, SCALE[min(7, step_idx // 4)], dur=1.6, amp=0.058, pan=0.0)

            elif sid == "SC02_inicio":
                if step_idx % 8 == 0:
                    _add_bass(dry, t, bass_root, dur=0.55, amp=0.10, bright=0.6)
                if step_idx % 4 == 0:
                    _add_arp(fx_bus, t, SCALE[(step_idx * 3) % len(SCALE)], dur=0.8, amp=0.042,
                             pan=0.45 * math.sin(step_idx * 0.7))

            elif sid == "SC03_vida":
                # Evolução harmónica acompanhando os 5 estágios morfológicos (a cada 4s sobe de brilho)
                stage_u = clamp01_f(loc / dur)
                if step_idx % 8 == 0:
                    _add_bass(dry, t, bass_root, dur=0.55, amp=0.105, bright=0.5 + 0.7 * stage_u)
                if step_idx % 3 == 0:
                    oct_mul = 1.0 if stage_u < 0.45 else (1.5 if stage_u < 0.80 else 2.0)
                    _add_arp(fx_bus, t, SCALE[(step_idx * 2) % len(SCALE)] * oct_mul,
                             dur=0.68, amp=0.042, pan=0.42 * math.cos(step_idx * 0.6))

            elif sid in ("SC04_natureza", "SC05_escrita", "SC06_arquitectura"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.155)
                    _add_bass(dry, t, bass_root, dur=0.35, amp=0.11, bright=0.82)
                if step_idx % 2 == 1:
                    _add_hat(dry, t, rng, amp=0.030, pan=0.25 * math.cos(step_idx))
                if step_idx % 4 == 2:
                    _add_arp(fx_bus, t, chord[2] * 2.0, dur=0.85, amp=0.045, pan=-0.3)

            elif sid in ("SC07_newton", "SC08_instrumentos", "SC09_tempo"):
                if step_idx % 2 == 0:
                    _add_tick(dry, t, freq=2200.0 if (step_idx % 4 == 0) else 2850.0,
                              amp=0.062 if sid == "SC09_tempo" else 0.040,
                              pan=0.35 if (step_idx % 4 == 0) else -0.35)
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.145)
                if step_idx % 2 == 0:
                    _add_arp(fx_bus, t, SCALE[(step_idx // 2 + idx) % len(SCALE)],
                             dur=0.45, amp=0.042, pan=0.3 * math.sin(step_idx))

            elif sid in ("SC10_trabalho", "SC11_homem_maquina"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.19)
                if step_idx % 2 == 0:
                    _add_bass(dry, t, bass_root * (1.5 if step_idx % 8 == 6 else 1.0),
                              dur=0.20, amp=0.135, bright=1.15)
                _add_hat(dry, t, rng, amp=0.040 if step_idx % 2 == 1 else 0.020, pan=0.2 * math.sin(step_idx))
                if sid == "SC11_homem_maquina" and loc < 18.0:
                    _add_arp(fx_bus, t, SCALE[(step_idx * 2) % len(SCALE)] * 1.5,
                             dur=0.30, amp=0.044, pan=0.4 * math.cos(step_idx * 0.7), fm_idx=1.0)

            elif sid in ("SC12_vapor", "SC14_sadi"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.20)
                if step_idx % 2 == 0:
                    _add_bass(dry, t, bass_root, dur=0.22, amp=0.145, bright=1.30)
                if sid == "SC12_vapor" and step_idx % 4 == 2:
                    _add_steam_burst(dry, t, rng, amp=0.062, dur=0.24, pan=-0.2)
                if step_idx % 2 == 1:
                    _add_arp(fx_bus, t, chord[(step_idx // 2) % len(chord)] * 2.0, dur=0.45, amp=0.038)

            elif sid == "SC15_leis":
                cool_env = clamp01_f(1.0 - max(0.0, loc - 18.8) / 11.5)
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.18 * cool_env)
                    _add_bass(dry, t, bass_root, dur=0.30, amp=0.13 * (0.35 + 0.65 * cool_env), bright=0.9 * cool_env)
                if step_idx % 2 == 0:
                    _add_arp(fx_bus, t, chord[(step_idx // 2) % len(chord)] * 2.0,
                             dur=0.55, amp=0.044 * cool_env, fm_idx=0.8 * cool_env)

            elif sid == "SC16_boltzmann":
                if loc < 12.6:
                    prob = 0.42 if loc < 2.8 else 0.90
                    if rng.random() < prob:
                        f_drop = SCALE[int(rng.integers(0, len(SCALE)))] * (1.0 if rng.random() < 0.6 else 2.0)
                        _add_arp(fx_bus, t + float(rng.uniform(0.0, 0.08)), f_drop,
                                 dur=0.35, amp=0.040, pan=float(rng.uniform(-0.7, 0.7)), fm_idx=1.25)
                elif step_idx % 4 == 0:
                    _add_bass(dry, t, bass_root, dur=0.45, amp=0.13, bright=0.8)

            elif sid in ("SC17_sec20", "SC18_informacao", "SC19_inteligencia"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.21)
                if step_idx % 2 == 1:
                    _add_hat(dry, t, rng, amp=0.046, pan=0.25)
                _add_bass(dry, t, bass_root * (1.0 if step_idx % 4 != 3 else 1.5),
                          dur=0.13, amp=0.125 if step_idx % 2 == 0 else 0.075, bright=1.40)
                arp_f = SCALE[(step_idx * 3 + idx) % len(SCALE)] * (2.0 if sid == "SC18_informacao" else 1.5)
                _add_arp(fx_bus, t, arp_f, dur=0.24, amp=0.048, pan=0.48 * math.sin(step_idx * 0.6), fm_idx=0.9)
                if sid == "SC18_informacao" and 19.2 <= loc <= 20.4 and step_idx % 2 == 0:
                    _add_arp(fx_bus, t, 880.0 / (1.0 + 0.55 * (loc - 19.2)), dur=0.42, amp=0.078, fm_idx=1.4)

            elif sid == "SC20_fecho":
                if step_idx % 8 == 0 and loc < 11.2:
                    _add_bass(dry, t, bass_root, dur=0.75, amp=0.08, bright=0.35)

            t += STEP_16
            step_idx += 1

        if sid == "SC21_outro":
            i0, i1 = int(s0 * SR), min(n_samples, int(s1 * SR))
            fade_len = i1 - i0
            if fade_len > 0:
                tail = np.linspace(1.0, 0.0, fade_len, dtype=np.float32) ** 1.6
                dry[:, i0:i1] *= tail
                fx_bus[:, i0:i1] *= tail

    wet_fx = _fast_stereo_delay(fx_bus, delay_s=STEP_8, feedback=0.36)
    mix = dry + wet_fx

    rms_all = math.sqrt(float(np.mean(mix ** 2)) + 1e-12)
    target_rms = 0.16
    gain = target_rms / rms_all
    mix = np.tanh(mix * gain) * 0.90
    return mix.T.astype(np.float32)


def get_or_build_soundtrack(timeline: list[dict], total_dur: float,
                            cache_dir: Path) -> tuple[np.ndarray, Path]:
    """Gera ou lê do cache local soundtrack_v8.wav se a timeline não mudou."""
    sig = "|".join(f"{s['id']}:{s['dur']}" for s in timeline) + "|v8.2"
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
