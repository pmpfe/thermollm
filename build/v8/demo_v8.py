#!/usr/bin/env python3
"""TermoLLM v8.2 — «Conquistar o tempo» (Runtime Skia GPU + Áudio Electrónico em Tempo Real)."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
import skia

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build/v8"))
sys.path.insert(0, str(ROOT / "build/perf"))

from script_v8 import build_timeline
from shaders_v8 import compile_shaders, simulate_boltzmann_2d
from scenes_v8 import AssetBank, SceneRendererV8, TypeBank, W, H, skcol, GOLD, ACCENT
from audio_v8 import SR, get_or_build_soundtrack
from skia_gpu import SkiaTarget


def find_scene(timeline: list[dict], t: float) -> tuple[int, dict]:
    for idx, sc in enumerate(timeline):
        if sc["start"] <= t < sc["end"]:
            return idx, sc
    return len(timeline) - 1, timeline[-1]


def start_asset_preloader(assets: AssetBank) -> threading.Thread:
    initial = [
        ("cmb.jpg", "natural"), ("carina_nebula.jpg", "natural"), ("earth.jpg", "natural"),
    ]
    rest = [
        ("figuier_1870.png", "warm_plate"), ("biface_acheulean.jpg", "natural"),
        ("lascaux_painting.jpg", "natural"), ("plimpton_322.jpg", "natural"),
        ("euclid_p_oxy_29.jpg", "warm_plate"), ("antikythera_1.jpg", "natural"),
        ("stonehenge.jpg", "natural"), ("vitruvian_man.jpg", "natural"), ("pont_du_gard.jpg", "natural"),
        ("villard_perpetuum.jpg", "warm_plate"), ("batalha_monastery.jpg", "natural"),
        ("prague_clock.jpg", "natural"), ("ship.jpg", "natural"),
        ("blaeu_world_1664.jpg", "warm_plate"), ("cellarius_macrocosmica.jpg", "natural"),
        ("newton_principia.jpg", "etching_dark"), ("herschel_telescope_1789.jpg", "natural"),
        ("hooke_micrographia.jpg", "etching_dark"), ("merian_1705.jpg", "warm_plate"),
        ("harrison_chronometer.jpg", "natural"), ("stockholm_bracket_clock_1760s.jpg", "natural"),
        ("gros_horloge_rouen.jpg", "natural"), ("spinning_jenny.jpg", "natural"),
        ("jethro_tull_seed_drill_1762.png", "warm_plate"), ("diderot_watermill.jpg", "warm_plate"),
        ("soho_manufactory.jpg", "natural"), ("jaquetdroz_writer_interior.jpg", "natural"),
        ("jaquetdroz_writer.jpg", "natural"), ("albinus_anatomy.jpg", "warm_plate"),
        ("lamettrie.jpg", "warm_plate"), ("paley.jpg", "natural"),
        ("denis_papin_1689.jpg", "natural"), ("newcomen_beighton_1717.jpg", "warm_plate"),
        ("watt_painting.jpg", "natural"), ("sig_watt.png", "sig_light"),
        ("lazare_carnot.jpg", "natural"), ("lcarnot_1803_title.png", "etching_dark"),
        ("lcarnot_1803_p255_choc.png", "etching_dark"), ("sig_lazare.png", "sig_light"),
        ("sadi_carnot.jpg", "natural"), ("carnot_1824_title.png", "etching_dark"),
        ("carnot_1824_p38_quote.png", "etching_dark"), ("sig_sadi.png", "sig_light"),
        ("clapeyron_1837_fig1.png", "warm_plate"), ("joule_apparatus.png", "warm_plate"),
        ("clausius_quote.png", "etching_dark"), ("thomson_1852_p304.png", "warm_plate"),
        ("kelvin2.jpg", "natural"), ("boltzmann4.jpg", "natural"),
        ("boltzmann_1896_p115_wahrscheinlichkeit.png", "etching_dark"),
        ("solvay_1927.jpg", "natural"), ("eniac.jpg", "natural"), ("transistor_1947.jpg", "natural"),
        ("shannon_portrait.jpg", "natural"), ("turing_1928.jpg", "natural"),
        ("telstar_1.jpg", "natural"), ("arpanet_geo_1977.png", "etching_dark"),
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


def _check_pulse_status() -> tuple[str, str]:
    """Lê sink predefinido e volume no PulseAudio/PipeWire para diagnosticar som."""
    try:
        info = subprocess.check_output(["pactl", "info"], text=True, stderr=subprocess.DEVNULL)
        m_sink = re.search(r"Default Sink:\s*(\S+)", info)
        sink = m_sink.group(1) if m_sink else "?"
        mute_out = subprocess.check_output(["pactl", "get-sink-mute", "@DEFAULT_SINK@"], text=True, stderr=subprocess.DEVNULL)
        vol_out = subprocess.check_output(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], text=True, stderr=subprocess.DEVNULL)
        muted = "yes" in mute_out.lower()
        vols = [int(v) for v in re.findall(r"(\d+)%", vol_out)]
        vol_max = max(vols) if vols else 100
        warn = ""
        if muted or vol_max == 0:
            warn = f"SOM DO SISTEMA A {vol_max}%{' (MUTE)' if muted else ''} — VERIFICA VOLUME / BLUETOOTH"
        return f"sink={sink} vol={vol_max}% mute={muted}", warn
    except Exception:
        return "pactl indisponível", ""


def _pick_audio_device(sd):
    """Escolhe explicitamente 'pipewire' ou 'pulse' para chegar a Bluetooth/altifalantes via PulseAudio."""
    devs = sd.query_devices()
    for target in ("pipewire", "pulse"):
        for idx, d in enumerate(devs):
            if d.get("max_output_channels", 0) >= 2 and d.get("name", "").lower() == target:
                return idx, d["name"]
    return None, "default"


class AudioPlayer:
    """Motor de áudio estéreo em tempo real via PulseAudio/PipeWire sincronizado ao relógio da demo."""

    def __init__(self, track: np.ndarray | None, total_dur: float, start_t: float = 0.0) -> None:
        self.track = track
        self.total_dur = total_dur
        self.lock = threading.Lock()
        self.pos = float(start_t * SR)
        self.paused = False
        self.muted = False
        self.speed = 1.0
        self.stream = None
        self.out_latency = 0.0
        self.sys_warn = ""

        if self.track is not None:
            try:
                import sounddevice as sd
                dev_idx, dev_name = _pick_audio_device(sd)
                self.stream = sd.OutputStream(
                    device=dev_idx, samplerate=SR, channels=2, dtype="float32",
                    blocksize=1024, latency=0.06, callback=self._cb,
                )
                self.stream.start()
                self.out_latency = float(getattr(self.stream, "latency", 0.06) or 0.06)
                p_status, self.sys_warn = _check_pulse_status()
                print(f"Áudio activo: device='{dev_name}' ({p_status}, lat={self.out_latency*1000:.0f}ms)")
                if self.sys_warn:
                    print(f"AVISO ÁUDIO: {self.sys_warn}")
            except Exception as exc:
                print(f"Aviso: áudio sounddevice indisponível ({exc}); sem som.")
                self.stream = None

    def _cb(self, outdata, frames, time_info, status):
        with self.lock:
            if self.paused or self.track is None:
                outdata.fill(0.0)
                return
            n_max = self.track.shape[0]
            if self.speed == 1.0:
                i0 = int(self.pos)
                n_av = min(frames, max(0, n_max - i0))
                if n_av > 0 and not self.muted:
                    outdata[:n_av] = self.track[i0 : i0 + n_av]
                else:
                    outdata[:n_av].fill(0.0)
                if n_av < frames:
                    outdata[n_av:].fill(0.0)
                self.pos = min(float(n_max - 1), self.pos + frames)
            else:
                idx = self.pos + np.arange(frames, dtype=np.float64) * self.speed
                valid = idx < (n_max - 1)
                if not self.muted and np.any(valid):
                    iv = np.clip(idx[valid].astype(np.int64), 0, n_max - 1)
                    outdata[valid] = self.track[iv]
                    outdata[~valid] = 0.0
                else:
                    outdata.fill(0.0)
                self.pos = min(float(n_max - 1), self.pos + frames * self.speed)
            if self.pos >= self.total_dur * SR - 16:
                self.paused = True

    def get_t(self) -> float:
        with self.lock:
            return min(self.total_dur - 0.01, max(0.0, self.pos / SR - self.out_latency * self.speed))

    def seek(self, t: float) -> None:
        with self.lock:
            self.pos = float(max(0.0, min(self.total_dur - 0.05, t)) * SR)

    def close(self) -> None:
        if self.stream is not None:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass


def run_realtime(renderer: SceneRendererV8, timeline: list[dict], total_dur: float,
                 audio_track: np.ndarray | None, start_t: float = 0.0,
                 fullscreen: bool = False, width: int = 1600, height: int = 900) -> None:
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

    win = glfw.create_window(width, height, "Conquistar o tempo · TermoLLM v8.2 (Runtime Skia GPU)", monitor, None)
    if not win:
        glfw.terminate()
        raise RuntimeError("Não foi possível criar janela GLFW/EGL")

    glfw.make_context_current(win)
    glfw.swap_interval(1)

    iface = skia.GrGLInterface.MakeEGL()
    ctx = skia.GrDirectContext.MakeGL(iface)
    if ctx is None:
        glfw.destroy_window(win)
        glfw.terminate()
        raise RuntimeError("Falha ao criar Skia GrDirectContext via EGL")

    player = AudioPlayer(audio_track, total_dur, start_t=start_t)
    use_audio_clock = player.stream is not None
    state = {"t": start_t, "hud": True, "fullscreen": fullscreen, "win_w": 1600, "win_h": 900}
    speeds = [0.5, 1.0, 1.5, 2.0, 4.0]
    surf_cache = {"w": 0, "h": 0, "surf": None}
    bg_surf = skia.Surface.MakeRenderTarget(ctx, skia.Budgeted.kNo, skia.ImageInfo.MakeN32Premul(960, 540))
    stop_watch = threading.Event()

    def _watch_pulse():
        while not stop_watch.wait(3.0):
            _, wmsg = _check_pulse_status()
            player.sys_warn = wmsg

    if use_audio_clock:
        threading.Thread(target=_watch_pulse, daemon=True).start()

    def on_key(w, key, scancode, action, mods):
        if action not in (glfw.PRESS, glfw.REPEAT):
            return
        cur_t = player.get_t() if use_audio_clock else state["t"]
        if key in (glfw.KEY_ESCAPE, glfw.KEY_Q):
            glfw.set_window_should_close(w, True)
        elif key == glfw.KEY_SPACE and action == glfw.PRESS:
            with player.lock:
                player.paused = not player.paused
        elif key == glfw.KEY_M and action == glfw.PRESS:
            with player.lock:
                player.muted = not player.muted
        elif key == glfw.KEY_RIGHT:
            nt = min(total_dur - 0.05, cur_t + 5.0)
            state["t"] = nt
            player.seek(nt)
        elif key == glfw.KEY_LEFT:
            nt = max(0.0, cur_t - 5.0)
            state["t"] = nt
            player.seek(nt)
        elif key in (glfw.KEY_DOWN, glfw.KEY_N, glfw.KEY_PAGE_DOWN) and action == glfw.PRESS:
            idx, _ = find_scene(timeline, cur_t)
            if idx + 1 < len(timeline):
                nt = timeline[idx + 1]["start"] + 0.01
                state["t"] = nt
                player.seek(nt)
        elif key in (glfw.KEY_UP, glfw.KEY_P, glfw.KEY_PAGE_UP) and action == glfw.PRESS:
            idx, sc = find_scene(timeline, cur_t)
            nt = sc["start"] + 0.01 if (cur_t - sc["start"] > 1.5 or idx == 0) else timeline[idx - 1]["start"] + 0.01
            state["t"] = nt
            player.seek(nt)
        elif key == glfw.KEY_R and action == glfw.PRESS:
            state["t"] = 0.0
            player.seek(0.0)
            with player.lock:
                player.paused = False
        elif key == glfw.KEY_H and action == glfw.PRESS:
            state["hud"] = not state["hud"]
        elif key == glfw.KEY_RIGHT_BRACKET and action == glfw.PRESS:
            with player.lock:
                i = speeds.index(player.speed) if player.speed in speeds else 1
                player.speed = speeds[min(len(speeds) - 1, i + 1)]
        elif key == glfw.KEY_LEFT_BRACKET and action == glfw.PRESS:
            with player.lock:
                i = speeds.index(player.speed) if player.speed in speeds else 1
                player.speed = speeds[max(0, i - 1)]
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
    print("\nControlos Runtime v8.2:")
    print("  ESPAÇO       Pausa / Retomar   |   M   Silenciar / Som")
    print("  ← / →        Recuar / Avançar 5 s")
    print("  ↑ / ↓ (P/N)  Cena anterior / Próxima cena (1–21)")
    print("  [ / ]        Velocidade (0.5x .. 4x)")
    print("  H            Mostrar / ocultar HUD")
    print("  F            Ecrã inteiro / Janela")
    print("  R            Reiniciar   |   ESC / Q   Sair\n")

    last_wall = time.perf_counter()
    fps_ema = 60.0
    warn_poll_t = 0.0

    try:
        while not glfw.window_should_close(win):
            now = time.perf_counter()
            dt = min(0.1, max(0.0, now - last_wall))
            last_wall = now
            if dt > 1e-4:
                fps_ema = 0.92 * fps_ema + 0.08 * (1.0 / dt)

            if use_audio_clock:
                t = player.get_t()
                state["t"] = t
            else:
                with player.lock:
                    paused, spd = player.paused, player.speed
                if not paused:
                    state["t"] = min(total_dur - 0.01, state["t"] + dt * spd)
                t = state["t"]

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
            scale = min(fb_w / W, fb_h / H)
            ox, oy = (fb_w - W * scale) * 0.5, (fb_h - H * scale) * 0.5
            c.clear(skcol((16, 20, 28)))
            c.translate(ox, oy)
            c.scale(scale, scale)

            idx, sc = find_scene(timeline, t)
            renderer.render_scene(c, timeline, idx, t, bg_surf=bg_surf)

            if state["hud"]:
                with player.lock:
                    paused, muted, spd = player.paused, player.muted, player.speed
                mm, ss = divmod(int(t), 60)
                tm, ts = divmod(int(total_dur), 60)
                tag = f"CENA {sc['num']:02d}/21 · {mm:02d}:{ss:02d}/{tm:02d}:{ts:02d} · {spd:.1f}x · {fps_ema:.0f} fps"
                if muted:
                    tag += " · MUTE"
                if paused:
                    tag += " · PAUSA"
                renderer.tb.draw_line(c, tag, W - 44, 42, "body", 14, GOLD, alpha=0.82, align="right")
                if player.sys_warn and not muted:
                    renderer.tb.draw_line(c, player.sys_warn, W - 44, 66, "body", 13, ACCENT, alpha=0.92, align="right")

            c.restore()
            surf.flushAndSubmit()
            glfw.swap_buffers(win)
            glfw.poll_events()
    finally:
        stop_watch.set()
        player.close()
        ctx.releaseResourcesAndAbandonContext()
        glfw.destroy_window(win)
        glfw.terminate()


def export_stills(renderer: SceneRendererV8, timeline: list[dict], times: list[float], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with SkiaTarget(W, H, prefer_gpu=True) as target:
        print(f"Skia stills backend: {target.backend}")
        for t in times:
            idx, sc = find_scene(timeline, t)
            target.canvas.clear(skcol((16, 20, 28)))
            renderer.render_scene(target.canvas, timeline, idx, t)
            rgba = target.snapshot()
            p = out_dir / f"v8_sc{sc['num']:02d}_t{t:06.2f}.jpg"
            Image.fromarray(rgba, mode="RGBA").convert("RGB").save(p, quality=90)
            print("  still", p)


def main() -> None:
    ap = argparse.ArgumentParser(description="TermoLLM v8.2 — Conquistar o tempo (Runtime Skia GPU + Som)")
    ap.add_argument("--play", action="store_true", help="Abre janela interativa em tempo real (predefinição)")
    ap.add_argument("--fullscreen", action="store_true", help="Inicia em ecrã inteiro")
    ap.add_argument("--no-audio", action="store_true", help="Executa sem banda sonora")
    ap.add_argument("--start", type=float, default=0.0, help="Tempo inicial (segundos)")
    ap.add_argument("--scene", type=int, default=0, help="Começar na cena N (1..21)")
    ap.add_argument("--stills", type=str, default="", help="Lista de segundos separada por vírgula")
    ap.add_argument("--all-stills", action="store_true", help="Gera frames de revisão em build/v8/review/")
    ap.add_argument("--render", action="store_true", help="Renderiza MP4 1080p25 com som em deliver/inercia/")
    ap.add_argument("--out", type=str, default="", help="Caminho opcional de saída para --render")
    ap.add_argument("--hw", action="store_true", help="Usa VAAPI HW encode em --render")
    args = ap.parse_args()

    timeline, total_dur = build_timeline()
    print(f"Carregando assets, shaders SkSL, Boltzmann 2D e banda electrónica ({total_dur:.1f}s)...")
    t0 = time.perf_counter()
    assets = AssetBank()
    bg_loader = start_asset_preloader(assets)
    tb = TypeBank()
    shaders = compile_shaders()
    gas_sim = simulate_boltzmann_2d(duration=14.0, fps=25, n_particles=240, seed=7)
    renderer = SceneRendererV8(assets, tb, shaders, gas_sim)

    audio_track, wav_path = (None, None)
    if not args.no_audio and not args.all_stills and not args.stills:
        audio_track, wav_path = get_or_build_soundtrack(timeline, total_dur, ROOT / "build/v8/audio")
    print(f"Inicializado em {time.perf_counter() - t0:.2f}s.")

    if args.all_stills:
        bg_loader.join()
        times = [sc["start"] + min(sc["dur"] * 0.62, max(2.2, sc["dur"] - 2.0)) for sc in timeline]
        times[0] = 3.5
        times[-1] = timeline[-1]["start"] + 4.0
        export_stills(renderer, timeline, times, ROOT / "build/v8/review/stills")
        return

    if args.stills:
        bg_loader.join()
        times = [float(x.strip()) for x in args.stills.split(",") if x.strip()]
        export_stills(renderer, timeline, times, ROOT / "build/v8/review/stills")
        return

    if args.render:
        bg_loader.join()
        if wav_path is None:
            _, wav_path = get_or_build_soundtrack(timeline, total_dur, ROOT / "build/v8/audio")
        out_mp4 = Path(args.out) if args.out else (ROOT / "deliver/inercia/conquistar_o_tempo_v8_1080p25.mp4")
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        fps = 25
        total_frames = int(round(total_dur * fps))
        if args.hw and os.path.exists("/dev/dri/renderD128"):
            v_enc = ["-vaapi_device", "/dev/dri/renderD128", "-vf", "format=nv12,hwupload", "-c:v", "h264_vaapi", "-qp", "20"]
        else:
            v_enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p"]
        cmd = [
            "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
            "-i", str(wav_path), *v_enc, "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4),
        ]
        with SkiaTarget(W, H, prefer_gpu=True) as target:
            bg_surf = (
                skia.Surface.MakeRenderTarget(target.context.direct, skia.Budgeted.kNo,
                                              skia.ImageInfo.MakeN32Premul(960, 540))
                if target.context is not None else None
            )
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            try:
                for f in range(total_frames):
                    t = f / fps
                    idx, sc = find_scene(timeline, t)
                    target.canvas.clear(skcol((16, 20, 28)))
                    renderer.render_scene(target.canvas, timeline, idx, t, bg_surf=bg_surf)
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
    bg_loader.join()
    run_realtime(renderer, timeline, total_dur, audio_track, start_t=start_t, fullscreen=args.fullscreen)


if __name__ == "__main__":
    main()
