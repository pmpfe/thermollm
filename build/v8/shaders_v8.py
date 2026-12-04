"""Shaders GPU SkSL e simulação Maxwell-Boltzmann 2D para v8."""

from __future__ import annotations

import math
import numpy as np
import skia

# Fundo escuro arquival contínuo (carvão / ardósia) com vinheta suave e grão subtil
_SKSL_DARK_PLATE = """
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
    float dist = length(d * float2(1.12, 1.0));
    float vig = 1.0 - smoothstep(0.30, 0.98, dist) * u_vignette;
    float ramp = 1.0 + (0.5 - uv.y) * 0.03;
    float n = (hash12(fragCoord + float2(u_time * 31.0, u_time * 17.0)) - 0.5) * u_grain;
    float3 col = clamp(u_base * vig * ramp + n, 0.0, 1.0);
    return half4(col, 1.0);
}
"""

# Campo cósmico primordial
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
    float2 warp = float2(cos(angle), sin(angle)) * (0.14 * sin(r * 4.0 - u_time * 0.35));
    float f = fbm(uv * 2.8 + warp + float2(u_time * 0.045, -u_time * 0.025));
    float f2 = fbm(uv * 5.2 - float2(u_time * 0.035, u_time * 0.05) + f);

    float3 bg = float3(0.051, 0.063, 0.086);
    float3 warm = float3(0.88, 0.35, 0.21);
    float3 cool = float3(0.45, 0.65, 0.78);
    float3 tint = mix(warm, cool, clamp(u_cool, 0.0, 1.0));

    float glow = smoothstep(0.32, 0.85, f * 0.65 + f2 * 0.35);
    float core = exp(-r * r * (2.6 + 2.2 * u_cool));
    float3 col = bg + tint * (glow * 0.22 + core * 0.16);

    float star = pow(hash21(floor(fragCoord * 0.5)), 48.0) * (0.4 + 0.6 * sin(u_time * 1.8 + fragCoord.x));
    col += float3(0.95, 0.93, 0.88) * star * 0.50;
    return half4(clamp(col, 0.0, 1.0), 1.0);
}
"""

# Convecção térmica subtil para fogo/vapor/motores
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
    float2 q = float2(uv.x * 3.8, uv.y * 2.6 + u_time * 0.20);
    p += 0.6 * noise(q);
    p += 0.3 * noise(q * 2.1 + float2(0.0, u_time * 0.32));
    float3 base = float3(0.082, 0.078, 0.071);
    float3 hot = float3(0.86, 0.35, 0.20);
    float3 cold = float3(0.38, 0.58, 0.67);
    float grad = smoothstep(0.0, 1.0, 1.0 - uv.y);
    float3 col = base + mix(cold, hot, grad) * p * 0.14 * u_intensity;
    return half4(clamp(col, 0.0, 1.0), 1.0);
}
"""

# Malha de informação / rede minimalista
_SKSL_LATTICE = """
uniform float2 u_res;
uniform float u_time;
uniform float u_fade;

half4 main(float2 fragCoord) {
    float2 uv = (fragCoord - 0.5 * u_res) / u_res.y;
    float3 base = float3(0.051, 0.063, 0.086);

    float2 g = uv * 8.5;
    float2 cell = fract(g) - 0.5;
    float2 id = floor(g);
    float d = length(cell);
    float pulse = 0.5 + 0.5 * sin(u_time * 1.2 + id.x * 0.9 + id.y * 1.3);
    float node = smoothstep(0.11, 0.02, d) * (0.35 + 0.65 * pulse);

    float grid_x = smoothstep(0.022, 0.0, abs(cell.x)) * 0.13;
    float grid_y = smoothstep(0.022, 0.0, abs(cell.y)) * 0.13;
    float wave = 0.5 + 0.5 * sin(length(uv) * 7.0 - u_time * 1.0);

    float3 cyan = float3(0.45, 0.65, 0.78);
    float3 amber = float3(0.88, 0.35, 0.21);
    float3 accent = mix(cyan, amber, wave * 0.42);
    float vig = 1.0 - smoothstep(0.25, 0.95, length(uv));

    float3 col = base + accent * (node * 0.36 + (grid_x + grid_y) * wave * 0.42) * vig * u_fade;
    return half4(clamp(col, 0.0, 1.0), 1.0);
}
"""


def compile_shaders() -> dict[str, skia.RuntimeEffect]:
    specs = {
        "dark_plate": _SKSL_DARK_PLATE,
        "cosmos": _SKSL_COSMOS,
        "heat": _SKSL_HEAT,
        "lattice": _SKSL_LATTICE,
    }
    out = {}
    for k, src in specs.items():
        eff = skia.RuntimeEffect.MakeForShader(src)
        if eff is None:
            raise RuntimeError(f"Falha ao compilar SkSL '{k}'")
        out[k] = eff
    return out


def draw_shader_rect(canvas: skia.Canvas, eff: skia.RuntimeEffect,
                     w: int, h: int, uniforms: list[float]) -> None:
    data = np.asarray(uniforms, dtype=np.float32).tobytes()
    shader = eff.makeShader(data)
    canvas.drawRect(skia.Rect.MakeWH(w, h), skia.Paint(Shader=shader))


def simulate_boltzmann_2d(duration: float = 16.0, fps: int = 25,
                          n_particles: int = 240, seed: int = 7) -> dict:
    """Simulação 2D de discos rígidos com velocidades iniciais Maxwell-Boltzmann.

    Divisória estanque até t=2,2s; colisões par-a-par elásticas (não atravessam a parede
    enquanto fechada) e entropia de Boltzmann por ocupação de células em espaço de fases
    (posição 4x3 x energia cinética 2 níveis): S(t) ∝ ln(N! / Π n_i!), exibindo
    flutuações estatísticas reais no equilíbrio.
    """
    rng = np.random.default_rng(seed)
    half = n_particles // 2
    substeps = 4
    dt = 1.0 / (fps * substeps)
    n_frames = int(duration * fps) + 2

    pos = np.zeros((n_particles, 2), dtype=np.float32)
    vel = np.zeros((n_particles, 2), dtype=np.float32)
    pos[:half, 0] = rng.uniform(0.03, 0.47, half)
    pos[half:, 0] = rng.uniform(0.53, 0.97, n_particles - half)
    pos[:, 1] = rng.uniform(0.04, 0.96, n_particles)

    # Velocidades iniciais gaussianas (distribuição de Maxwell-Boltzmann em 2D)
    vel[:half] = rng.normal(0.0, 0.40, (half, 2)).astype(np.float32)
    vel[half:] = rng.normal(0.0, 0.14, (n_particles - half, 2)).astype(np.float32)

    radius = 0.011
    min_d = 2.0 * radius
    min_d2 = min_d * min_d
    wall_open_t = 2.2
    lg_n = math.lgamma(n_particles + 1)

    out_pos = np.zeros((n_frames, n_particles, 2), dtype=np.float32)
    out_spd = np.zeros((n_frames, n_particles), dtype=np.float32)
    out_logw = np.zeros(n_frames, dtype=np.float32)

    for f in range(n_frames):
        t = f / fps
        wall_closed = t < wall_open_t
        for _ in range(substeps):
            pos += vel * dt
            for dim in (0, 1):
                ml = pos[:, dim] < radius
                pos[ml, dim] = radius
                vel[ml, dim] = np.abs(vel[ml, dim])
                mr = pos[:, dim] > 1.0 - radius
                pos[mr, dim] = 1.0 - radius
                vel[mr, dim] = -np.abs(vel[mr, dim])
            if wall_closed:
                hh = pos[:half, 0] > 0.5 - radius
                pos[:half, 0][hh] = 0.5 - radius
                vel[:half, 0][hh] = -np.abs(vel[:half, 0][hh])
                ch = pos[half:, 0] < 0.5 + radius
                pos[half:, 0][ch] = 0.5 + radius
                vel[half:, 0][ch] = np.abs(vel[half:, 0][ch])

            dx = pos[:, 0:1] - pos[:, 0:1].T
            dy = pos[:, 1:2] - pos[:, 1:2].T
            d2 = dx * dx + dy * dy
            iu, ju = np.triu_indices(n_particles, k=1)
            hits = np.flatnonzero(d2[iu, ju] < min_d2)
            for idx in hits:
                i, j = int(iu[idx]), int(ju[idx])
                if wall_closed and ((i < half) != (j < half)):
                    continue
                rx = pos[i, 0] - pos[j, 0]
                ry = pos[i, 1] - pos[j, 1]
                dist = math.hypot(rx, ry)
                if dist < 1e-6:
                    continue
                nx, ny = rx / dist, ry / dist
                vn = (vel[i, 0] - vel[j, 0]) * nx + (vel[i, 1] - vel[j, 1]) * ny
                if vn < 0.0:
                    vel[i, 0] -= vn * nx
                    vel[i, 1] -= vn * ny
                    vel[j, 0] += vn * nx
                    vel[j, 1] += vn * ny
                ov = 0.5 * (min_d - dist)
                pos[i, 0] += nx * ov
                pos[i, 1] += ny * ov
                pos[j, 0] -= nx * ov
                pos[j, 1] -= ny * ov

        out_pos[f] = pos
        out_spd[f] = np.linalg.norm(vel, axis=1)

        gx = np.clip((pos[:, 0] * 4).astype(int), 0, 3)
        gy = np.clip((pos[:, 1] * 3).astype(int), 0, 2)
        ke = 0.5 * (vel[:, 0] ** 2 + vel[:, 1] ** 2)
        eb = (ke > 0.06).astype(int)
        cell = (gx * 3 + gy) * 2 + eb
        counts = np.bincount(cell, minlength=24)
        out_logw[f] = float(lg_n - sum(math.lgamma(int(c) + 1) for c in counts))

    return {
        "pos": out_pos,
        "spd": out_spd,
        "logw": out_logw,
        "wall_open_t": wall_open_t,
        "fps": fps,
    }
