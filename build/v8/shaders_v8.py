"""Shaders GPU SkSL contínuos com morfogénese entre mundos e simulação Boltzmann 2D."""

from __future__ import annotations

import math
import numpy as np
import skia

# Paletas e pesos atmosféricos para todas as cenas (nunca preto puro: tons profundos, ricos e legíveis).
# Cada entrada: c_base(3), c_glow(3), c_accent(3), weights=(cosmos, strata, astro, heat, lattice), glow_xy=(gx, gy)
BG_PRESETS: dict[str, dict] = {
    "primordial": {
        "c_base": (0.075, 0.105, 0.175),
        "c_glow": (0.28, 0.22, 0.34),
        "c_accent": (0.86, 0.42, 0.24),
        "w": (0.95, 0.05, 0.10, 0.05, 0.00),
        "gxy": (0.64, 0.48),
    },
    "primordial_bio": {
        "c_base": (0.070, 0.130, 0.165),
        "c_glow": (0.14, 0.32, 0.30),
        "c_accent": (0.76, 0.64, 0.34),
        "w": (0.55, 0.45, 0.15, 0.10, 0.00),
        "gxy": (0.34, 0.52),
    },
    "earth_ochre": {
        "c_base": (0.165, 0.122, 0.095),
        "c_glow": (0.36, 0.22, 0.13),
        "c_accent": (0.90, 0.46, 0.22),
        "w": (0.08, 0.72, 0.00, 0.55, 0.00),
        "gxy": (0.66, 0.54),
    },
    "earth_stone": {
        "c_base": (0.145, 0.135, 0.118),
        "c_glow": (0.29, 0.25, 0.19),
        "c_accent": (0.78, 0.63, 0.38),
        "w": (0.05, 0.85, 0.22, 0.12, 0.00),
        "gxy": (0.55, 0.48),
    },
    "prussian": {
        "c_base": (0.082, 0.125, 0.190),
        "c_glow": (0.17, 0.26, 0.37),
        "c_accent": (0.79, 0.65, 0.39),
        "w": (0.25, 0.10, 0.90, 0.00, 0.05),
        "gxy": (0.42, 0.48),
    },
    "prussian_clock": {
        "c_base": (0.102, 0.132, 0.178),
        "c_glow": (0.23, 0.26, 0.31),
        "c_accent": (0.83, 0.66, 0.37),
        "w": (0.10, 0.15, 1.00, 0.00, 0.10),
        "gxy": (0.58, 0.46),
    },
    "bronze_draft": {
        "c_base": (0.148, 0.125, 0.105),
        "c_glow": (0.31, 0.24, 0.17),
        "c_accent": (0.84, 0.58, 0.30),
        "w": (0.00, 0.35, 0.75, 0.25, 0.05),
        "gxy": (0.50, 0.52),
    },
    "forge_amber": {
        "c_base": (0.168, 0.108, 0.088),
        "c_glow": (0.40, 0.20, 0.12),
        "c_accent": (0.92, 0.42, 0.21),
        "w": (0.00, 0.25, 0.15, 0.95, 0.00),
        "gxy": (0.62, 0.58),
    },
    "forge_iron": {
        "c_base": (0.132, 0.120, 0.118),
        "c_glow": (0.26, 0.21, 0.18),
        "c_accent": (0.82, 0.47, 0.28),
        "w": (0.00, 0.30, 0.45, 0.55, 0.05),
        "gxy": (0.38, 0.50),
    },
    "cooling_slate": {
        "c_base": (0.092, 0.125, 0.165),
        "c_glow": (0.20, 0.24, 0.30),
        "c_accent": (0.52, 0.70, 0.84),
        "w": (0.20, 0.35, 0.15, 0.35, 0.15),
        "gxy": (0.52, 0.46),
    },
    "indigo_phase": {
        "c_base": (0.086, 0.118, 0.188),
        "c_glow": (0.18, 0.24, 0.38),
        "c_accent": (0.85, 0.45, 0.28),
        "w": (0.18, 0.15, 0.25, 0.15, 0.65),
        "gxy": (0.35, 0.50),
    },
    "indigo_electric": {
        "c_base": (0.095, 0.132, 0.205),
        "c_glow": (0.20, 0.30, 0.42),
        "c_accent": (0.48, 0.74, 0.88),
        "w": (0.15, 0.10, 0.35, 0.08, 0.85),
        "gxy": (0.62, 0.48),
    },
    "lattice_blue": {
        "c_base": (0.078, 0.115, 0.182),
        "c_glow": (0.16, 0.28, 0.40),
        "c_accent": (0.45, 0.75, 0.90),
        "w": (0.30, 0.05, 0.15, 0.00, 1.00),
        "gxy": (0.50, 0.50),
    },
    "lattice_violet": {
        "c_base": (0.102, 0.106, 0.188),
        "c_glow": (0.24, 0.22, 0.40),
        "c_accent": (0.78, 0.62, 0.88),
        "w": (0.42, 0.05, 0.10, 0.00, 0.92),
        "gxy": (0.65, 0.48),
    },
    "horizon_dusk": {
        "c_base": (0.085, 0.110, 0.172),
        "c_glow": (0.22, 0.26, 0.36),
        "c_accent": (0.86, 0.66, 0.39),
        "w": (0.75, 0.22, 0.18, 0.00, 0.25),
        "gxy": (0.50, 0.54),
    },
}


# Shader contínuo unificado: transforma geometricamente e cromaticamente o fundo anterior (A)
# no fundo actual (B) com distorção orgânica de fronteira em vez de corte súbito ou fade cinzento.
_SKSL_WORLD = """
uniform float2 u_res;
uniform float u_time;
uniform float u_morph;
uniform float3 u_baseA;
uniform float3 u_baseB;
uniform float3 u_glowA;
uniform float3 u_glowB;
uniform float3 u_accA;
uniform float3 u_accB;
uniform float4 u_wA;      // cosmos, strata, astro, heat
uniform float4 u_wB;
uniform float2 u_latAB;   // latticeA, latticeB
uniform float4 u_gxyAB;   // gxA, gyA, gxB, gyB

float hash21(float2 p) {
    p = fract(p * float2(127.1, 311.7));
    p += dot(p, p + 41.32);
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

float fbm(float2 p) {
    float v = 0.0;
    float a = 0.5;
    for (int i = 0; i < 4; i++) {
        v += a * noise(p);
        p = p * 2.02 + float2(11.3, 5.7);
        a *= 0.5;
    }
    return v;
}

half4 main(float2 fragCoord) {
    float2 uv = fragCoord / u_res;
    float aspect = u_res.x / max(1.0, u_res.y);
    float2 p = (fragCoord - 0.5 * u_res) / u_res.y;

    // Fronteira orgânica de transformação entre mundo A e mundo B
    float n_warp = fbm(p * 2.4 + float2(u_time * 0.04, -u_time * 0.03));
    float sweep = uv.x * 0.40 + uv.y * 0.22 + clamp(n_warp, 0.0, 1.0) * 0.38;
    float m = smoothstep(sweep - 0.25, sweep + 0.25, u_morph * 1.50 - 0.25);

    float3 base = mix(u_baseA, u_baseB, m);
    float3 glow_c = mix(u_glowA, u_glowB, m);
    float3 acc_c = mix(u_accA, u_accB, m);
    float4 w = mix(u_wA, u_wB, m);
    float w_lat = mix(u_latAB.x, u_latAB.y, m);
    float2 gxy = mix(u_gxyAB.xy, u_gxyAB.zw, m);

    float2 gpos = float2((gxy.x - 0.5) * aspect, gxy.y - 0.5);
    float d_glow = length(p - gpos);
    float halo = exp(-d_glow * d_glow * 2.3);

    // 1) Cosmos / Nebulosa + estrelas esparsas apenas em cenas cósmicas (sem ruído granular regular)
    float n_cos = fbm(p * 2.5 + float2(u_time * 0.03, -u_time * 0.02));
    float n_cos2 = fbm(p * 4.8 - float2(u_time * 0.02, u_time * 0.03) + n_cos);
    float2 scell = floor(fragCoord * 0.25);
    float2 s_jit = float2(hash21(scell + 1.3), hash21(scell + 9.7)) * 2.5;
    float s_dist = length(fract(fragCoord * 0.25) - 0.5 + (s_jit - 1.25) * 0.2);
    float star = step(0.992, hash21(scell)) * smoothstep(0.45, 0.05, s_dist) * (0.45 + 0.55 * sin(u_time * 1.4 + scell.x));
    float3 cosmos_layer = glow_c * (0.42 * smoothstep(0.25, 0.85, n_cos * 0.6 + n_cos2 * 0.4))
                        + acc_c * (0.14 * star) + float3(0.95, 0.92, 0.86) * star * 0.55;

    // 2) Estratos geológicos / textura mineral orgânica
    float topo = fbm(float2(p.x * 2.2 + 0.2 * sin(p.y * 2.5), p.y * 3.8 + u_time * 0.012));
    float contour = abs(fract(topo * 9.0) - 0.5);
    float strata_line = smoothstep(0.06, 0.0, contour) * 0.14;
    float3 strata_layer = glow_c * (topo * 0.30) + acc_c * strata_line;

    // 3) Geometria astrolábio / engenharia (arcos e meridianos muito subtis)
    float r_ast = length(p - float2(gpos.x * 0.45, 0.0));
    float ang = atan(p.y, p.x - gpos.x * 0.45);
    float ring1 = smoothstep(0.0045, 0.0, abs(r_ast - 0.42));
    float ring2 = smoothstep(0.0040, 0.0, abs(r_ast - 0.68));
    float ring3 = smoothstep(0.0035, 0.0, abs(r_ast - 0.94));
    float spoke = smoothstep(0.010, 0.0, abs(sin(ang * 6.0 + u_time * 0.04))) * 0.25;
    float grid_fine = (smoothstep(0.015, 0.0, abs(fract(p.x * 5.0) - 0.5))
                     + smoothstep(0.015, 0.0, abs(fract(p.y * 5.0) - 0.5))) * 0.05;
    float3 astro_layer = acc_c * ((ring1 + ring2 + ring3) * 0.15 + spoke * 0.06 + grid_fine * 0.45);

    // 4) Plumas térmicas ascendentes
    float h_noise = fbm(float2(p.x * 3.2, p.y * 2.4 + u_time * 0.18));
    float up_grad = smoothstep(0.1, 1.0, 1.0 - uv.y * 0.9);
    float3 heat_layer = acc_c * (h_noise * up_grad * 0.20) + glow_c * (h_noise * 0.22);

    // 5) Malha discreta de informação / microestados
    float2 g = p * 7.5;
    float2 cell = fract(g) - 0.5;
    float2 cid = floor(g);
    float pulse = 0.45 + 0.55 * sin(u_time * 1.1 + cid.x * 0.85 + cid.y * 1.25);
    float node = smoothstep(0.085, 0.015, length(cell)) * pulse;
    float gx = smoothstep(0.020, 0.0, abs(cell.x)) * 0.11;
    float gy = smoothstep(0.020, 0.0, abs(cell.y)) * 0.11;
    float3 lat_layer = acc_c * (node * 0.22 + (gx + gy) * 0.42);

    // Luz ambiente central suave (vinheta leve nas bordas sem escurecer demasiado)
    float vig = 1.0 - smoothstep(0.45, 1.15, length(uv - 0.5)) * 0.28;
    float grain = (hash21(fragCoord * 0.73 + u_time * 11.0) - 0.5) * 0.016;

    float3 col = base * (0.94 + 0.22 * halo) + glow_c * (halo * 0.34);
    col += w.x * cosmos_layer + w.y * strata_layer + w.z * astro_layer + w.w * heat_layer + w_lat * lat_layer;
    // Brilho subtil ao longo da onda de morfogénese entre cenas
    float frontier = exp(-pow((m - 0.5) * 4.5, 2.0)) * (1.0 - abs(u_morph * 2.0 - 1.0));
    col += acc_c * frontier * 0.07;

    col = clamp(col * vig + grain, 0.0, 1.0);
    return half4(col, 1.0);
}
"""


def compile_shaders() -> dict[str, skia.RuntimeEffect]:
    eff = skia.RuntimeEffect.MakeForShader(_SKSL_WORLD)
    if eff is None:
        raise RuntimeError("Falha ao compilar SkSL '_SKSL_WORLD'")
    return {"world": eff}


def draw_morph_bg(canvas: skia.Canvas, eff: skia.RuntimeEffect,
                  w: int, h: int, t: float, bg_a: str, bg_b: str, morph: float) -> None:
    """Desenha fundo SkSL que morfa continuamente entre dois presets atmosféricos."""
    pa = BG_PRESETS.get(bg_a, BG_PRESETS["primordial"])
    pb = BG_PRESETS.get(bg_b, BG_PRESETS["primordial"])
    uniforms = [
        float(w), float(h),
        float(t),
        float(max(0.0, min(1.0, morph))),
        *pa["c_base"],
        *pb["c_base"],
        *pa["c_glow"],
        *pb["c_glow"],
        *pa["c_accent"],
        *pb["c_accent"],
        pa["w"][0], pa["w"][1], pa["w"][2], pa["w"][3],
        pb["w"][0], pb["w"][1], pb["w"][2], pb["w"][3],
        pa["w"][4], pb["w"][4],
        pa["gxy"][0], pa["gxy"][1], pb["gxy"][0], pb["gxy"][1],
    ]
    data = np.asarray(uniforms, dtype=np.float32).tobytes()
    shader = eff.makeShader(data)
    canvas.drawRect(skia.Rect.MakeWH(w, h), skia.Paint(Shader=shader))


def simulate_boltzmann_2d(duration: float = 16.0, fps: int = 25,
                          n_particles: int = 240, seed: int = 7) -> dict:
    """Simulação 2D de discos rígidos com velocidades iniciais Maxwell-Boltzmann."""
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

    vel[:half] = rng.normal(0.0, 0.40, (half, 2)).astype(np.float32)
    vel[half:] = rng.normal(0.0, 0.14, (n_particles - half, 2)).astype(np.float32)

    radius = 0.011
    min_d = 2.0 * radius
    min_d2 = min_d * min_d
    wall_open_t = 2.8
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
