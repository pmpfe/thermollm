#!/usr/bin/env python3
"""TermoLLM v8 — «Conquistar o tempo» (Runtime Skia GPU em tempo real + export opcional)."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from PIL import Image
import skia

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build/v8"))
sys.path.insert(0, str(ROOT / "build/perf"))

from script_v8 import build_timeline
from shaders_v8 import compile_shaders, simulate_boltzmann_2d
from scenes_v8 import AssetBank, SceneRendererV8, TypeBank, W, H, ease, clamp01, skcol, IVORY, GOLD, MUTED
from skia_gpu import SkiaTarget


def find_scene(timeline: list[dict], t: float) -> tuple[int, dict]:
    for idx, sc in enumerate(timeline):
        if sc["start"] <= t < sc["end"]:
            return idx, sc
    return len(timeline) - 1, timeline[-1]


def start_asset_preloader(assets: AssetBank) -> threading.Thread:
    """Carrega assets iniciais de imediato e os restantes em background sem bloquear a janela."""
    initial = [
        ("cmb.jpg", "natural"), ("carina_nebula.jpg", "natural"), ("earth.jpg", "natural"),
        ("haeckel_stephoidea.jpg", "natural"), ("haeckel_tree_1874.jpg", "warm_plate"),
        ("figuier_1870.png", "warm_plate"), ("biface_acheulean.jpg", "natural"),
    ]
    rest = [
        ("lascaux_painting.jpg", "natural"), ("plimpton_322.jpg", "natural"),
        ("euclid_p_oxy_29.jpg", "warm_plate"), ("antikythera_1.jpg", "natural"),
        ("stonehenge.jpg", "natural"), ("pont_du_gard.jpg", "natural"),
        ("villard_perpetuum.jpg", "warm_plate"), ("batalha_monastery.jpg", "natural"),
        ("prague_clock.jpg", "natural"), ("ship.jpg", "natural"),
        ("blaeu_world_1664.jpg", "natural"), ("cellarius_macrocosmica.jpg", "natural"),
        ("newton_principia.jpg", "warm_plate"), ("herschel_telescope_1789.jpg", "natural"),
        ("hooke_micrographia.jpg", "warm_plate"), ("merian_1705.jpg", "natural"),
        ("harrison_chronometer.jpg", "natural"), ("stockholm_bracket_clock_1760s.jpg", "natural"),
        ("gros_horloge_rouen.jpg", "natural"), ("spinning_jenny.jpg", "natural"),
        ("jethro_tull_seed_drill_1762.png", "warm_plate"), ("diderot_watermill.jpg", "natural"),
        ("soho_manufactory.jpg", "natural"), ("jaquetdroz_writer_interior.jpg", "natural"),
        ("jaquetdroz_writer.jpg", "natural"), ("vaucanson_duck2.jpg", "warm_plate"),
        ("albinus_anatomy.jpg", "natural"), ("lamettrie.jpg", "warm_plate"),
        ("paley.jpg", "natural"), ("denis_papin_1689.jpg", "natural"),
        ("newcomen_beighton_1717.jpg", "warm_plate"), ("watt_painting.jpg", "natural"),
        ("sig_watt.png", "sig_light"), ("lazare_carnot.jpg", "natural"),
        ("lcarnot_1803_title.png", "warm_plate"), ("lcarnot_1803_p255_choc.png", "warm_plate"),
        ("sig_lazare.png", "sig_light"), ("sadi_carnot.jpg", "natural"),
        ("carnot_1824_title.png", "warm_plate"), ("carnot_1824_p38_quote.png", "warm_plate"),
        ("sig_sadi.png", "sig_light"), ("clapeyron_1837_fig1.png", "warm_plate"),
        ("joule_apparatus.png", "warm_plate"), ("joule_1843_p839_equivalent.png", "warm_plate"),
        ("clausius.jpg", "natural"), ("clausius_quote.png", "warm_plate"),
        ("thomson_1852_p304.png", "warm_plate"), ("kelvin2.jpg", "natural"),
        ("boltzmann4.jpg", "natural"), ("boltzmann_1896_p115_wahrscheinlichkeit.png", "warm_plate"),
        ("solvay_1927.jpg", "natural"), ("eniac.jpg", "natural"), ("transistor_1947.jpg", "natural"),
        ("shannon_portrait.jpg", "natural"), ("turing_1928.jpg", "natural"),
        ("telstar_1.jpg", "natural"), ("arpanet_1977.png", "warm_plate"),
        ("skia_v8_landauer.png", "natural"), ("skia_v8_horizon.png", "natural"),
    ]
    for fn, mode in initial:
        assets.get(fn, mode)

    def _bg():
        for fn, mode in rest:
            try:
                assets.get(fn, mode)
            except Exception:
                pass

    th = threading.Thread(target=_bg, daemon=True)
    th.start()
    return th


def run_realtime(renderer: SceneRendererV8, timeline: list[dict], total_dur: float,
                 start_t: float = 0.0, fullscreen: bool = False,
                 width: int = 1600, height: int = 900) -> None:
    import glfw

    if not glfw.init():
        raise RuntimeError("Falha ao inicializar GLFW")

    glfw.window_hint(glfw.CONTEXT_CREATION_API, glfw.EGL_CONTEXT_API)
    glfw.window_hint(glfw.STENCIL_BITS, 8)
    glfw.window_hint(glfw.SAMPLES, 0)
    glfw.window_hint(glfw.RESIZABLE, glfw.TRUE)

    monitor = glfw.get_primary_monitor() if fullscreen else None
    if fullscreen and monitor:
        mode = glfw.get_video_mode(monitor)
        width, height = mode.size.width, mode.size.height

    win = glfw.create_window(width, height, "Conquistar o tempo · TermoLLM v8 (Runtime Skia GPU)", monitor, None)
    if not win:
        glfw.terminate()
        raise RuntimeError("Não foi possível criar janela GLFW/EGL")

    glfw.make_context_current(win)
    glfw.swap_interval(1)  # vsync 60 Hz

    iface = skia.GrGLInterface.MakeEGL()
    ctx = skia.GrDirectContext.MakeGL(iface)
    if ctx is None:
        glfw.destroy_window(win)
        glfw.terminate()
        raise RuntimeError("Falha ao criar Skia GrDirectContext via EGL")

    state = {
        "t": start_t,
        "paused": False,
        "speed": 1.0,
        "hud": True,
        "fullscreen": fullscreen,
        "win_w": 1600,
        "win_h": 900,
    }
    speeds = [0.5, 1.0, 1.5, 2.0, 4.0]
    surf_cache = {"w": 0, "h": 0, "surf": None}

    def on_key(w, key, scancode, action, mods):
        if action not in (glfw.PRESS, glfw.REPEAT):
            return
        if key in (glfw.KEY_ESCAPE, glfw.KEY_Q):
            glfw.set_window_should_close(w, True)
        elif key == glfw.KEY_SPACE and action == glfw.PRESS:
            state["paused"] = not state["paused"]
        elif key == glfw.KEY_RIGHT:
            state["t"] = min(total_dur - 0.05, state["t"] + 5.0)
        elif key == glfw.KEY_LEFT:
            state["t"] = max(0.0, state["t"] - 5.0)
        elif key in (glfw.KEY_DOWN, glfw.KEY_N, glfw.KEY_PAGE_DOWN) and action == glfw.PRESS:
            idx, _ = find_scene(timeline, state["t"])
            if idx + 1 < len(timeline):
                state["t"] = timeline[idx + 1]["start"] + 0.01
        elif key in (glfw.KEY_UP, glfw.KEY_P, glfw.KEY_PAGE_UP) and action == glfw.PRESS:
            idx, sc = find_scene(timeline, state["t"])
            if state["t"] - sc["start"] > 1.5:
                state["t"] = sc["start"] + 0.01
            elif idx > 0:
                state["t"] = timeline[idx - 1]["start"] + 0.01
        elif key == glfw.KEY_R and action == glfw.PRESS:
            state["t"] = 0.0
            state["paused"] = False
        elif key == glfw.KEY_H and action == glfw.PRESS:
            state["hud"] = not state["hud"]
        elif key == glfw.KEY_RIGHT_BRACKET and action == glfw.PRESS:
            cur_i = speeds.index(state["speed"]) if state["speed"] in speeds else 1
            state["speed"] = speeds[min(len(speeds) - 1, cur_i + 1)]
        elif key == glfw.KEY_LEFT_BRACKET and action == glfw.PRESS:
            cur_i = speeds.index(state["speed"]) if state["speed"] in speeds else 1
            state["speed"] = speeds[max(0, cur_i - 1)]
        elif key == glfw.KEY_F and action == glfw.PRESS:
            mon = glfw.get_primary_monitor()
            if not state["fullscreen"] and mon:
                vm = glfw.get_video_mode(mon)
                glfw.set_window_monitor(w, mon, 0, 0, vm.size.width, vm.size.height, vm.refresh_rate)
                state["fullscreen"] = True
            else:
                glfw.set_window_monitor(w, None, 100, 80, state["win_w"], state["win_h"], 0)
                state["fullscreen"] = False

    glfw.set_key_callback(win, on_key)
    print("\nControlos Runtime v8:")
    print("  ESPAÇO       Pausa / Retomar")
    print("  ← / →        Recuar / Avançar 5 s")
    print("  ↑ / ↓ (P/N)  Cena anterior / Próxima cena (1–21)")
    print("  [ / ]        Velocidade (0.5x .. 4x)")
    print("  H            Mostrar / ocultar HUD")
    print("  F            Ecrã inteiro / Janela")
    print("  R            Reiniciar   |   ESC / Q   Sair\n")

    last_wall = time.perf_counter()
    fps_ema = 60.0

    try:
        while not glfw.window_should_close(win):
            now = time.perf_counter()
            dt = min(0.1, max(0.0, now - last_wall))
            last_wall = now
            if dt > 1e-4:
                fps_ema = 0.92 * fps_ema + 0.08 * (1.0 / dt)

            if not state["paused"]:
                state["t"] += dt * state["speed"]
                if state["t"] >= total_dur:
                    state["t"] = total_dur - 0.01
                    state["paused"] = True

            fb_w, fb_h = glfw.get_framebuffer_size(win)
            if fb_w <= 0 or fb_h <= 0:
                glfw.poll_events()
                continue

            if surf_cache["w"] != fb_w or surf_cache["h"] != fb_h:
                be_rt = skia.GrBackendRenderTarget(fb_w, fb_h, 0, 8, skia.GrGLFramebufferInfo(0, 0x8058))
                surf_cache["surf"] = skia.Surface.MakeFromBackendRenderTarget(
                    ctx, be_rt, skia.kBottomLeft_GrSurfaceOrigin, skia.kRGBA_8888_ColorType, None
                )
                surf_cache["w"], surf_cache["h"] = fb_w, fb_h

            surf = surf_cache["surf"]
            c = surf.getCanvas()
            c.save()
            # Letterbox / fit exato 16:9 mantendo proporção 1920x1080
            scale = min(fb_w / W, fb_h / H)
            ox = (fb_w - W * scale) * 0.5
            oy = (fb_h - H * scale) * 0.5
            c.clear(skcol((8, 10, 14)))
            c.translate(ox, oy)
            c.scale(scale, scale)

            t = state["t"]
            idx, sc = find_scene(timeline, t)
            renderer.render_scene(c, sc, t)

            # Dissolve suave entre cenas
            if idx + 1 < len(timeline) and t > sc["end"] - 0.35:
                fade_a = clamp01((t - (sc["end"] - 0.35)) / 0.35)
                c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=skcol((10, 12, 16), fade_a * 0.72)))
            elif idx > 0 and t < sc["start"] + 0.35:
                fade_a = 1.0 - clamp01((t - sc["start"]) / 0.35)
                c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=skcol((10, 12, 16), fade_a * 0.72)))

            if state["hud"]:
                mm, ss = divmod(int(t), 60)
                tm, ts = divmod(int(total_dur), 60)
                tag = f"CENA {sc['num']:02d}/21 · {mm:02d}:{ss:02d}/{tm:02d}:{ts:02d} · {state['speed']:.1f}x · {fps_ema:.0f} fps"
                if state["paused"]:
                    tag += " · PAUSA"
                renderer.tb.draw_line(c, tag, W - 44, 42, "sans", 14, GOLD, alpha=0.80, align="right")

            c.restore()
            surf.flushAndSubmit()
            glfw.swap_buffers(win)
            glfw.poll_events()
    finally:
        ctx.releaseResourcesAndAbandonContext()
        glfw.destroy_window(win)
        glfw.terminate()


def export_stills(renderer: SceneRendererV8, timeline: list[dict], times: list[float], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with SkiaTarget(W, H, prefer_gpu=True) as target:
        print(f"Skia stills backend: {target.backend}")
        for t in times:
            _, sc = find_scene(timeline, t)
            target.canvas.clear(skcol((10, 12, 16)))
            renderer.render_scene(target.canvas, sc, t)
            rgba = target.snapshot()
            p = out_dir / f"v8_sc{sc['num']:02d}_t{t:06.2f}.jpg"
            Image.fromarray(rgba, mode="RGBA").convert("RGB").save(p, quality=90)
            print("  still", p)


def main() -> None:
    ap = argparse.ArgumentParser(description="TermoLLM v8 — Conquistar o tempo (Runtime Skia GPU)")
    ap.add_argument("--play", action="store_true", help="Abre janela interativa em tempo real (predefinição)")
    ap.add_argument("--fullscreen", action="store_true", help="Inicia em ecrã inteiro")
    ap.add_argument("--start", type=float, default=0.0, help="Tempo inicial (segundos)")
    ap.add_argument("--scene", type=int, default=0, help="Começar na cena N (1..21)")
    ap.add_argument("--stills", type=str, default="", help="Lista de segundos separada por vírgula")
    ap.add_argument("--all-stills", action="store_true", help="Gera 1 frame representativo por cena em build/v8/review/")
    ap.add_argument("--render", action="store_true", help="Renderiza MP4 silencioso 1080p25 em deliver/v8/")
    ap.add_argument("--hw", action="store_true", help="Usa VAAPI HW encode em --render")
    args = ap.parse_args()

    timeline, total_dur = build_timeline()
    print(f"Carregando assets, fontes, shaders SkSL e simulação Boltzmann 2D ({total_dur:.1f}s total)...")
    t0 = time.perf_counter()
    assets = AssetBank()
    bg_loader = start_asset_preloader(assets)
    tb = TypeBank()
    shaders = compile_shaders()
    gas_sim = simulate_boltzmann_2d(duration=16.0, fps=25, n_particles=240, seed=7)
    renderer = SceneRendererV8(assets, tb, shaders, gas_sim)
    print(f"Inicializado em {time.perf_counter() - t0:.2f}s (demais assets a carregar em background).")

    if args.all_stills:
        bg_loader.join()
        times = [sc["start"] + min(sc["dur"] * 0.62, max(2.2, sc["dur"] - 2.0)) for sc in timeline]
        times[0] = 3.2
        times[-1] = timeline[-1]["start"] + 3.0
        export_stills(renderer, timeline, times, ROOT / "build/v8/review/stills")
        return

    if args.stills:
        bg_loader.join()
        times = [float(x.strip()) for x in args.stills.split(",") if x.strip()]
        export_stills(renderer, timeline, times, ROOT / "build/v8/review/stills")
        return

    if args.render:
        bg_loader.join()
        out_mp4 = ROOT / "deliver/v8/conquistar_o_tempo_v8_1080p25.mp4"
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        fps = 25
        total_frames = int(round(total_dur * fps))
        if args.hw and os.path.exists("/dev/dri/renderD128"):
            cmd = [
                "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                "-vaapi_device", "/dev/dri/renderD128",
                "-vf", "format=nv12,hwupload",
                "-c:v", "h264_vaapi", "-qp", "20", "-movflags", "+faststart", str(out_mp4),
            ]
        else:
            cmd = [
                "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4),
            ]
        with SkiaTarget(W, H, prefer_gpu=True) as target:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            try:
                for f in range(total_frames):
                    t = f / fps
                    _, sc = find_scene(timeline, t)
                    target.canvas.clear(skcol((10, 12, 16)))
                    renderer.render_scene(target.canvas, sc, t)
                    proc.stdin.write(target.snapshot().tobytes())
                    if (f + 1) % 250 == 0 or f + 1 == total_frames:
                        print(f"  frame {f + 1}/{total_frames}", flush=True)
            finally:
                proc.stdin.close()
                rc = proc.wait()
                if rc != 0:
                    raise RuntimeError(f"ffmpeg terminou com código {rc}")
        print("Renderização concluída:", out_mp4)
        return

    start_t = args.start
    if 1 <= args.scene <= len(timeline):
        start_t = timeline[args.scene - 1]["start"]
    run_realtime(renderer, timeline, total_dur, start_t=start_t, fullscreen=args.fullscreen)


if __name__ == "__main__":
    main()
