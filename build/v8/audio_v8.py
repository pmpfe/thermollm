"""Banda sonora electrónica procedural sincronizada para TermoLLM v8 (44.1 kHz estéreo)."""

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
    """Baixo sintético tipo Juno/Moog com ataque rápido e filtro decrescente."""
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
    i0 = int(t0 * SR)
    _mix(buf, i0, sig, pan=0.0)


def _add_arp(buf: np.ndarray, t0: float, freq: float, dur: float = 0.35,
             amp: float = 0.07, pan: float = 0.0, fm_idx: float = 0.7) -> None:
    """Arpejo electrónico FM cristalino com brilho dinâmico."""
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
    n = int(0.26 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Queda rápida de frequência 135 Hz -> 44 Hz
    f_inst = 44.0 + 91.0 * np.exp(-t / 0.028)
    phase = 2.0 * math.pi * np.cumsum(f_inst) / SR
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / 0.095)
    sig = amp * env * np.tanh(1.4 * np.sin(phase))
    _mix(buf, int(t0 * SR), sig, pan=0.0)


def _add_hat(buf: np.ndarray, t0: float, rng: np.random.Generator,
             amp: float = 0.045, dur: float = 0.055, pan: float = 0.12) -> None:
    n = max(32, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    # Realce passa-alto simples (diferença primeira)
    hp = np.empty_like(noise)
    hp[0] = noise[0]
    hp[1:] = noise[1:] - 0.88 * noise[:-1]
    env = np.exp(-t / (dur * 0.28))
    _mix(buf, int(t0 * SR), amp * env * hp, pan=pan)


def _add_tick(buf: np.ndarray, t0: float, freq: float = 2400.0,
              amp: float = 0.07, pan: float = 0.0) -> None:
    n = int(0.05 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.exp(-t / 0.007)
    sig = amp * env * (0.65 * np.sin(2.0 * math.pi * freq * t) + 0.35 * np.sin(2.0 * math.pi * freq * 1.62 * t))
    _mix(buf, int(t0 * SR), sig, pan=pan)


def _add_riser(buf: np.ndarray, t_end: float, rng: np.random.Generator,
               dur: float = 1.2, amp: float = 0.06) -> None:
    """Swell electrónico de transição alinhado ao corte de cena."""
    n = int(dur * SR)
    i0 = int((t_end - dur) * SR)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / dur
    # Sweep de tom + ruído filtrado em subida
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
    """Eco ping-pong estéreo em colcheias (112 BPM) com decaimento limpo."""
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
    """Sintetiza banda sonora electrónica contínua alinhada às 21 cenas e compassos."""
    rng = np.random.default_rng(seed)
    n_samples = int(math.ceil((total_dur + 0.5) * SR))
    dry = np.zeros((2, n_samples), dtype=np.float32)
    fx_bus = np.zeros((2, n_samples), dtype=np.float32)

    # Acordes por cena (em Hz, progressão centrada em Ré menor / Dórico / Fá / Lá)
    CHORDS = {
        "SC01_intro":       [73.42, 110.00, 146.83, 220.00, 329.63],  # Dm9
        "SC02_inicio":      [73.42, 110.00, 164.81, 174.61, 261.63],  # Dm7
        "SC03_vida":        [87.31, 130.81, 196.00, 220.00, 329.63],  # Fmaj9
        "SC04_natureza":    [65.41, 98.00, 146.83, 196.00],           # Csus2/G
        "SC05_escrita":     [82.41, 123.47, 164.81, 246.94, 293.66],  # Em7
        "SC06_arquitectura":[73.42, 110.00, 146.83, 220.00, 293.66],  # D5/A
        "SC07_newton":      [87.31, 130.81, 174.61, 261.63, 329.63],  # Fmaj7
        "SC08_instrumentos":[65.41, 130.81, 196.00, 261.63, 392.00],  # C5 open
        "SC09_tempo":       [98.00, 146.83, 220.00, 293.66],          # Gsus2
        "SC10_trabalho":    [55.00, 110.00, 164.81, 220.00, 261.63],  # Am7
        "SC11_homem_maquina":[73.42, 110.00, 146.83, 174.61, 261.63], # Dm7
        "SC12_vapor":       [49.00, 73.42, 110.00, 146.83, 233.08],   # Gm/D
        "SC13_lazare":      [58.27, 87.31, 130.81, 174.61],           # Bbmaj7
        "SC14_sadi":        [65.41, 98.00, 146.83, 220.00],           # C6
        "SC15_leis":        [55.00, 82.41, 130.81, 164.81],           # Am -> arrefece
        "SC16_boltzmann":   [73.42, 110.00, 164.81, 220.00, 293.66],  # D Dorian
        "SC17_sec20":       [58.27, 116.54, 174.61, 261.63, 349.23],  # Bbadd9
        "SC18_informacao":  [65.41, 130.81, 196.00, 246.94, 329.63],  # Cmaj7
        "SC19_inteligencia":[73.42, 110.00, 164.81, 220.00, 277.18],  # D9/A
        "SC20_fecho":       [55.00, 82.41, 110.00, 164.81, 261.63],   # Am9 suspenso
        "SC21_outro":       [73.42, 110.00, 146.83, 220.00],          # Dm resolução
    }

    # Escalas para arpejos (D Dórico: D E F G A B C)
    SCALE = [293.66, 329.63, 349.23, 392.00, 440.00, 493.88, 523.25, 587.33]

    for idx, sc in enumerate(timeline):
        sid = sc["id"]
        s0, s1, dur = sc["start"], sc["end"], sc["dur"]
        chord = CHORDS.get(sid, [73.42, 110.0, 164.81, 220.0])
        warm = 0.72 if sid in ("SC12_vapor", "SC13_lazare", "SC17_sec20") else 0.42
        pad_amp = 0.075 if idx not in (0, 20) else 0.085
        _add_pad(dry, max(0.0, s0 - 0.8), min(total_dur, s1 + 0.8), chord,
                 amp=pad_amp, fade=1.4, warm=warm)

        # Riser suave antes da entrada da maioria das cenas (excepção intro/fecho)
        if 1 <= idx <= 19:
            _add_riser(fx_bus, s0 + 0.05, rng, dur=1.1, amp=0.045)

        # Impacto / sino cristalino exato em cada transição de texto (beat)
        for bi, (bt0, _, _) in enumerate(sc.get("beats", [])):
            bt_abs = s0 + bt0
            if bi == 0:
                _add_kick(dry, bt_abs, amp=0.14 if idx > 0 else 0.0)
                _add_arp(fx_bus, bt_abs, chord[-1] * 2.0, dur=1.4, amp=0.055, pan=-0.25, fm_idx=0.4)
            else:
                _add_arp(fx_bus, bt_abs, chord[-2] * 2.0, dur=1.1, amp=0.05, pan=0.25, fm_idx=0.55)

        # Padrão rítmico contextual em grade 112 BPM por cena
        t = s0
        step_idx = 0
        bass_root = chord[0]
        while t < s1 - 0.05:
            # SC01 Intro: brilho ascendente em semínimas
            if sid == "SC01_intro" and step_idx % 4 == 0:
                _add_arp(fx_bus, t, SCALE[min(7, step_idx // 4)], dur=1.6, amp=0.06, pan=0.0)

            # SC02-SC03: pulso sub suave + gotas cristalinas
            elif sid in ("SC02_inicio", "SC03_vida"):
                if step_idx % 8 == 0:
                    _add_bass(dry, t, bass_root, dur=0.55, amp=0.10, bright=0.6)
                if step_idx % 3 == 0:
                    _add_arp(fx_bus, t, SCALE[(step_idx * 3 + idx) % len(SCALE)],
                             dur=0.75, amp=0.042, pan=0.45 * math.sin(step_idx * 0.8))

            # SC04-SC06: percussão grave + harmónicos de civilização
            elif sid in ("SC04_natureza", "SC05_escrita", "SC06_arquitectura"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.16)
                    _add_bass(dry, t, bass_root, dur=0.35, amp=0.11, bright=0.8)
                if step_idx % 2 == 1:
                    _add_hat(dry, t, rng, amp=0.032, pan=0.25 * math.cos(step_idx))
                if step_idx % 4 == 2:
                    _add_arp(fx_bus, t, chord[2] * 2.0, dur=0.85, amp=0.048, pan=-0.3)

            # SC07-SC09: escape de relógio exacto + arpejo orbital
            elif sid in ("SC07_newton", "SC08_instrumentos", "SC09_tempo"):
                if step_idx % 2 == 0:
                    _add_tick(dry, t, freq=2200.0 if (step_idx % 4 == 0) else 2850.0,
                              amp=0.065 if sid == "SC09_tempo" else 0.042,
                              pan=0.35 if (step_idx % 4 == 0) else -0.35)
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.15)
                if step_idx % 2 == 0:
                    _add_arp(fx_bus, t, SCALE[(step_idx // 2 + idx) % len(SCALE)],
                             dur=0.45, amp=0.045, pan=0.3 * math.sin(step_idx))

            # SC10-SC11: groove industrial + autómatos (caixa de música electrónica)
            elif sid in ("SC10_trabalho", "SC11_homem_maquina"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.20)
                if step_idx % 2 == 0:
                    _add_bass(dry, t, bass_root * (1.5 if step_idx % 8 == 6 else 1.0),
                              dur=0.20, amp=0.14, bright=1.2)
                _add_hat(dry, t, rng, amp=0.042 if step_idx % 2 == 1 else 0.022, pan=0.2 * math.sin(step_idx))
                if sid == "SC11_homem_maquina" and (t - s0) < 12.2:
                    _add_arp(fx_bus, t, SCALE[(step_idx * 2) % len(SCALE)] * 1.5,
                             dur=0.30, amp=0.046, pan=0.4 * math.cos(step_idx * 0.7), fm_idx=1.1)

            # SC12-SC14: Vapor (pistão de ruído) + Carnot
            elif sid in ("SC12_vapor", "SC13_lazare", "SC14_sadi"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.21)
                if step_idx % 2 == 0:
                    _add_bass(dry, t, bass_root, dur=0.22, amp=0.15, bright=1.35)
                if sid == "SC12_vapor" and step_idx % 4 == 2:
                    _add_steam_burst(dry, t, rng, amp=0.065, dur=0.24, pan=-0.2)
                if sid == "SC13_lazare" and 4.6 <= (t - s0) <= 10.5 and step_idx % 3 == 0:
                    damp = math.exp(-((t - s0 - 4.6) / 2.6))
                    _add_tick(dry, t, freq=1400.0 + 700.0 * damp, amp=0.08 * damp, pan=0.0)
                if step_idx % 2 == 1:
                    _add_arp(fx_bus, t, chord[(step_idx // 2) % len(chord)] * 2.0, dur=0.45, amp=0.04)

            # SC15: Leis -> calor arrefece progressivamente no fim
            elif sid == "SC15_leis":
                cool_env = clamp01_f(1.0 - max(0.0, (t - s0) - 10.5) / 7.5)
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.18 * cool_env)
                    _add_bass(dry, t, bass_root, dur=0.30, amp=0.13 * (0.4 + 0.6 * cool_env), bright=0.9 * cool_env)
                if step_idx % 2 == 0:
                    _add_arp(fx_bus, t, chord[(step_idx // 2) % len(chord)] * 2.0,
                             dur=0.55, amp=0.045 * cool_env, fm_idx=0.8 * cool_env)

            # SC16: Boltzmann -> nuvem granular estocástica durante simulação (0..8.5s)
            elif sid == "SC16_boltzmann":
                local = t - s0
                if local < 8.6:
                    # Densidade aumenta quando a divisória abre a 2.2s
                    prob = 0.45 if local < 2.2 else 0.92
                    if rng.random() < prob:
                        f_drop = SCALE[int(rng.integers(0, len(SCALE)))] * (1.0 if rng.random() < 0.6 else 2.0)
                        _add_arp(fx_bus, t + float(rng.uniform(0.0, 0.08)), f_drop,
                                 dur=0.35, amp=0.042, pan=float(rng.uniform(-0.7, 0.7)), fm_idx=1.3)
                elif step_idx % 4 == 0:
                    _add_bass(dry, t, bass_root, dur=0.45, amp=0.13, bright=0.8)

            # SC17-SC19: Séc XX / Informação / IA -> electro rítmico vivo + telemetria
            elif sid in ("SC17_sec20", "SC18_informacao", "SC19_inteligencia"):
                if step_idx % 4 == 0:
                    _add_kick(dry, t, amp=0.22)
                if step_idx % 2 == 1:
                    _add_hat(dry, t, rng, amp=0.05, pan=0.25)
                _add_bass(dry, t, bass_root * (1.0 if step_idx % 4 != 3 else 1.5),
                          dur=0.13, amp=0.13 if step_idx % 2 == 0 else 0.08, bright=1.45)
                arp_f = SCALE[(step_idx * 3 + idx) % len(SCALE)] * (2.0 if sid == "SC18_informacao" else 1.5)
                _add_arp(fx_bus, t, arp_f, dur=0.24, amp=0.052, pan=0.48 * math.sin(step_idx * 0.6), fm_idx=0.95)
                if sid == "SC18_informacao" and 10.6 <= (t - s0) <= 11.4 and step_idx % 2 == 0:
                    # Pulso descendente de reset (Landauer)
                    _add_arp(fx_bus, t, 880.0 / (1.0 + 0.5 * (t - s0 - 10.6)), dur=0.4, amp=0.08, fm_idx=1.5)

            # SC20: Fecho filosófico -> espaço amplo, 3 sinos limpos nas perguntas
            elif sid == "SC20_fecho":
                if step_idx % 8 == 0:
                    _add_bass(dry, t, bass_root, dur=0.75, amp=0.08, bright=0.35)

            t += STEP_16
            step_idx += 1

        # Fade suave final da cena 21 (Outro)
        if sid == "SC21_outro":
            i0, i1 = int(s0 * SR), min(n_samples, int(s1 * SR))
            fade_len = i1 - i0
            if fade_len > 0:
                tail = np.linspace(1.0, 0.0, fade_len, dtype=np.float32) ** 1.6
                dry[:, i0:i1] *= tail
                fx_bus[:, i0:i1] *= tail

    # Eco ping-pong apenas no bus de arpejos/sinos (mantém baixo/kick secos e firmes)
    wet_fx = _fast_stereo_delay(fx_bus, delay_s=STEP_8, feedback=0.38)
    mix = dry + wet_fx

    # Normalização e soft limiter transparente (~ -1.2 dBFS pico, bom volume sem distorção)
    rms_all = math.sqrt(float(np.mean(mix ** 2)) + 1e-12)
    target_rms = 0.14
    gain = target_rms / rms_all
    mix = np.tanh(mix * gain) * 0.88
    return mix.T.astype(np.float32)  # (N, 2)


def clamp01_f(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def get_or_build_soundtrack(timeline: list[dict], total_dur: float,
                            cache_dir: Path) -> tuple[np.ndarray, Path]:
    """Gera ou lê do cache local soundtrack_v8.wav se a timeline não mudou."""
    sig = "|".join(f"{s['id']}:{s['dur']}" for s in timeline)
    h = hashlib.sha256(sig.encode()).hexdigest()[:12]
    cache_dir.mkdir(parents=True, exist_ok=True)
    wav_path = cache_dir / f"soundtrack_v8_{h}.wav"
    if wav_path.is_file():
        with wave.open(str(wav_path), "rb") as w:
            if w.getnchannels() == 2 and w.getframerate() == SR:
                raw = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
                arr = raw.reshape(-1, 2).astype(np.float32) / 32768.0
                return arr, wav_path

    # Limpa caches antigos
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
