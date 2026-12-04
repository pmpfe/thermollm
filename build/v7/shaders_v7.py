"""Shaders GPU SkSL (skia.RuntimeEffect) e simulação física 2D para TermoLLM v7."""

from __future__ import annotations

import math
import numpy as np
import skia

# ── SkSL 1: Papel táctil / vinheta viva ────────────────────────────────────
_SKSL_PAPER = """
uniform float2 u_res;
uniform float u_time;
uniform float3 u_base;
uniform float u_vignette;
uniform float u_grain;

float hash12(float2 p) {
    float3 p3 = fract(float3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

half4 main(float2 fragCoord) {
    float2 uv = fragCoord / u_res;
    float2 d = uv - float2(0.5, 0.48);
    float dist = length(d * float2(1.15, 1.0));
    float vig = 1.0 - smoothstep(0.32, 0.96, dist) * u_vignette;
    float ramp = 1.0 + (0.5 - uv.y) * 0.025;
    float n = (hash12(fragCoord + float2(u_time * 37.0, u_time * 19.0)) - 0.5) * u_grain;
    float3 col = clamp(u_base * vig * ramp + n, 0.0, 1.0);
    return half4(col, 1.0);
}
"""

# ── SkSL 2: Campo cósmico primordial / expansão térmica ────────────────────
_SKSL_COSMOS = """
uniform float2 u_res;
uniform float u_time;
uniform float u_cool;

float hash21(float2 p) {
    p = fract(p * float2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float noise(float2 p) {
    float2 i = floor(p);
    float2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + float2(1.0, 0.0));
    float c = hash21(i + float2(0.0, 1.0));
    float d = hash21(i + float2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(float2 p) {
    float v = 0.0;
    float a = 0.5;
    for (int i = 0; i < 4; i++) {
        v += a * noise(p);
        p = p * 2.03 + float2(13.1, 7.7);
        a *= 0.5;
    }
    return v;
}

half4 main(float2 fragCoord) {
    float2 uv = (fragCoord - 0.5 * u_res) / u_res.y;
    float r = length(uv);
    float angle = atan(uv.y, uv.x);
    float2 warp = float2(cos(angle), sin(angle)) * (0.15 * sin(r * 4.0 - u_time * 0.4));
    float f = fbm(uv * 2.8 + warp + float2(u_time * 0.05, -u_time * 0.03));
    float f2 = fbm(uv * 5.6 - float2(u_time * 0.04, u_time * 0.06) + f);

    float3 bg = float3(0.045, 0.055, 0.075);
    float3 warm = float3(0.88, 0.35, 0.21);
    float3 cool = float3(0.42, 0.64, 0.72);
    float3 tint = mix(warm, cool, clamp(u_cool, 0.0, 1.0));

    float glow = smoothstep(0.32, 0.85, f * 0.65 + f2 * 0.35);
    float core = exp(-r * r * (2.6 + 2.2 * u_cool));
    float3 col = bg + tint * (glow * 0.24 + core * 0.18);

    // micro estrelas subtis
    float star = pow(hash21(floor(fragCoord * 0.5)), 48.0) * (0.4 + 0.6 * sin(u_time * 2.0 + fragCoord.x));
    col += float3(0.95, 0.93, 0.88) * star * 0.55;
    return half4(clamp(col, 0.0, 1.0), 1.0);
}
"""

# ── SkSL 3: Convecção térmica / gradiente quente->frio ─────────────────────
_SKSL_HEAT = """
uniform float2 u_res;
uniform float u_time;
uniform float u_intensity;

float hash21(float2 p) {
    p = fract(p * float2(234.34, 567.21));
    p += dot(p, p + 34.45);
    return fract(p.x * p.y);
}

float noise(float2 p) {
    float2 i = floor(p);
    float2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(
        mix(hash21(i), hash21(i + float2(1.0, 0.0)), f.x),
        mix(hash21(i + float2(0.0, 1.0)), hash21(i + float2(1.0, 1.0)), f.x),
        f.y
    );
}

half4 main(float2 fragCoord) {
    float2 uv = fragCoord / u_res;
    float p = 0.0;
    float2 q = float2(uv.x * 4.0, uv.y * 2.8 + u_time * 0.22);
    p += 0.6 * noise(q);
    p += 0.3 * noise(q * 2.1 + float2(0.0, u_time * 0.35));
    float3 base = float3(0.055, 0.062, 0.078);
    float3 hot = float3(0.85, 0.33, 0.19);
    float3 cold = float3(0.38, 0.58, 0.67);
    float grad = smoothstep(0.0, 1.0, 1.0 - uv.y);
    float3 col = base + mix(cold, hot, grad) * p * 0.16 * u_intensity;
    return half4(clamp(col, 0.0, 1.0), 1.0);
}
"""

# ── SkSL 4: Malha de informação / rede neuronal minimalista ────────────────
_SKSL_LATTICE = """
uniform float2 u_res;
uniform float u_time;
uniform float u_fade;

half4 main(float2 fragCoord) {
    float2 uv = (fragCoord - 0.5 * u_res) / u_res.y;
    float3 base = float3(0.051, 0.063, 0.086);

    float2 g = uv * 9.0;
    float2 cell = fract(g) - 0.5;
    float2 id = floor(g);
    float d = length(cell);
    float pulse = 0.5 + 0.5 * sin(u_time * 1.4 + id.x * 0.9 + id.y * 1.3);
    float node = smoothstep(0.11, 0.02, d) * (0.35 + 0.65 * pulse);

    // linhas finas de ligação
    float grid_x = smoothstep(0.022, 0.0, abs(cell.x)) * 0.14;
    float grid_y = smoothstep(0.022, 0.0, abs(cell.y)) * 0.14;
    float wave = 0.5 + 0.5 * sin(length(uv) * 7.0 - u_time * 1.1);

    float3 cyan = float3(0.44, 0.64, 0.72);
    float3 amber = float3(0.88, 0.35, 0.21);
    float3 accent = mix(cyan, amber, wave * 0.45);
    float vig = 1.0 - smoothstep(0.25, 0.95, length(uv));

    float3 col = base + accent * (node * 0.38 + (grid_x + grid_y) * wave * 0.45) * vig * u_fade;
    return half4(clamp(col, 0.0, 1.0), 1.0);
}
"""


def compile_shaders() -> dict[str, skia.RuntimeEffect]:
    specs = {
        "paper": _SKSL_PAPER,
        "cosmos": _SKSL_COSMOS,
        "heat": _SKSL_HEAT,
        "lattice": _SKSL_LATTICE,
    }
    compiled = {}
    for name, src in specs.items():
        eff = skia.RuntimeEffect.MakeForShader(src)
        if eff is None:
            raise RuntimeError(f"Falha ao compilar shader SkSL '{name}'")
        compiled[name] = eff
    return compiled


def draw_shader_rect(canvas: skia.Canvas, eff: skia.RuntimeEffect,
                     w: int, h: int, uniforms: list[float]) -> None:
    data = np.asarray(uniforms, dtype=np.float32).tobytes()
    shader = eff.makeShader(data)
    paint = skia.Paint(Shader=shader)
    canvas.drawRect(skia.Rect.MakeWH(w, h), paint)


# ── Simulação real de gás elástico 2D (Boltzmann) ──────────────────────────
def simulate_gas_2d(duration: float = 16.0, fps: int = 25,
                    n_particles: int = 240, seed: int = 42) -> dict:
    """Simula 240 partículas elásticas em 2D com divisória aberta a t=2,8s.

    Devolve posições (F, N, 2), velocidades escalares (F, N), e série de entropia
    de mistura espacial normalizada S(t) ∈ [0, 1] calculada por contagem em células.
    """
    rng = np.random.default_rng(seed)
    half = n_particles // 2
    substeps = 4
    dt = 1.0 / (fps * substeps)
    n_frames = int(duration * fps) + 2

    pos = np.zeros((n_particles, 2), dtype=np.float32)
    vel = np.zeros((n_particles, 2), dtype=np.float32)

    # Câmara esquerda (quente, rápida) e câmara direita (fria, lenta)
    pos[:half, 0] = rng.uniform(0.03, 0.47, half)
    pos[half:, 0] = rng.uniform(0.53, 0.97, n_particles - half)
    pos[:, 1] = rng.uniform(0.04, 0.96, n_particles)

    ang_hot = rng.uniform(0, 2 * math.pi, half)
    spd_hot = rng.uniform(0.45, 0.72, half)
    vel[:half, 0] = np.cos(ang_hot) * spd_hot
    vel[:half, 1] = np.sin(ang_hot) * spd_hot

    ang_cold = rng.uniform(0, 2 * math.pi, n_particles - half)
    spd_cold = rng.uniform(0.10, 0.22, n_particles - half)
    vel[half:, 0] = np.cos(ang_cold) * spd_cold
    vel[half:, 1] = np.sin(ang_cold) * spd_cold

    radius = 0.011
    min_d = 2.0 * radius
    min_d2 = min_d * min_d

    out_pos = np.zeros((n_frames, n_particles, 2), dtype=np.float32)
    out_spd = np.zeros((n_frames, n_particles), dtype=np.float32)
    out_ent = np.zeros(n_frames, dtype=np.float32)
    out_mix = np.zeros(n_frames, dtype=np.float32)

    for f in range(n_frames):
        t = f / fps
        wall_closed = t < 2.8
        for _ in range(substeps):
            pos += vel * dt
            # Paredes exteriores
            mask_l = pos[:, 0] < radius
            pos[mask_l, 0] = radius
            vel[mask_l, 0] = np.abs(vel[mask_l, 0])

            mask_r = pos[:, 0] > 1.0 - radius
            pos[mask_r, 0] = 1.0 - radius
            vel[mask_r, 0] = -np.abs(vel[mask_r, 0])

            mask_b = pos[:, 1] < radius
            pos[mask_b, 1] = radius
            vel[mask_b, 1] = np.abs(vel[mask_b, 1])

            mask_t = pos[:, 1] > 1.0 - radius
            pos[mask_t, 1] = 1.0 - radius
            vel[mask_t, 1] = -np.abs(vel[mask_t, 1])

            # Divisória central enquanto fechada
            if wall_closed:
                hot_hit = (pos[:half, 0] > 0.5 - radius)
                pos[:half, 0][hot_hit] = 0.5 - radius
                vel[:half, 0][hot_hit] = -np.abs(vel[:half, 0][hot_hit])

                cold_hit = (pos[half:, 0] < 0.5 + radius)
                pos[half:, 0][cold_hit] = 0.5 + radius
                vel[half:, 0][cold_hit] = np.abs(vel[half:, 0][cold_hit])

            # Colisões elásticas par-a-par (N=240 vectorizado)
            dx = pos[:, 0:1] - pos[:, 0:1].T
            dy = pos[:, 1:2] - pos[:, 1:2].T
            d2 = dx * dx + dy * dy
            iu, ju = np.triu_indices(n_particles, k=1)
            hits = np.flatnonzero(d2[iu, ju] < min_d2)
            for idx in hits:
                i, j = int(iu[idx]), int(ju[idx])
                rx = pos[i, 0] - pos[j, 0]
                ry = pos[i, 1] - pos[j, 1]
                dist = math.hypot(rx, ry)
                if dist < 1e-6:
                    continue
                nx, ny = rx / dist, ry / dist
                dvx = vel[i, 0] - vel[j, 0]
                dvy = vel[i, 1] - vel[j, 1]
                vn = dvx * nx + dvy * ny
                if vn < 0.0:
                    vel[i, 0] -= vn * nx
                    vel[i, 1] -= vn * ny
                    vel[j, 0] += vn * nx
                    vel[j, 1] += vn * ny
                overlap = 0.5 * (min_d - dist)
                pos[i, 0] += nx * overlap
                pos[i, 1] += ny * overlap
                pos[j, 0] -= nx * overlap
                pos[j, 1] -= ny * overlap

        out_pos[f] = pos
        out_spd[f] = np.linalg.norm(vel, axis=1)

        # Fracção de mistura (células 6x4 para entropia estatística de Boltzmann)
        gx = np.clip((pos[:, 0] * 6).astype(int), 0, 5)
        gy = np.clip((pos[:, 1] * 4).astype(int), 0, 3)
        cell_idx = gx * 4 + gy
        h_counts = np.bincount(cell_idx[:half], minlength=24).astype(np.float32)
        c_counts = np.bincount(cell_idx[half:], minlength=24).astype(np.float32)
        # Entropia binária média por célula (0 = separadas, 1 = mistura uniforme)
        tot = h_counts + c_counts
        valid = tot > 0
        p_h = np.zeros(24, dtype=np.float32)
        p_h[valid] = h_counts[valid] / tot[valid]
        eps = 1e-6
        h_bin = np.zeros(24, dtype=np.float32)
        m = (p_h > eps) & (p_h < 1.0 - eps)
        h_bin[m] = -(p_h[m] * np.log2(p_h[m]) + (1.0 - p_h[m]) * np.log2(1.0 - p_h[m]))
        out_ent[f] = float(np.sum(h_bin * tot) / n_particles)
        out_mix[f] = float(np.mean(pos[:half, 0] > 0.5) + np.mean(pos[half:, 0] < 0.5))

    return {
        "pos": out_pos,
        "spd": out_spd,
        "entropy": out_ent,
        "mix": out_mix,
        "half": half,
    }
