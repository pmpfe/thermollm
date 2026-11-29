#!/usr/bin/env python3
"""Render paralelo do animático: N workers PIL/NumPy + concat ffmpeg.

Os intervalos são divididos por frames inteiros (soma exacta = 7450), sem
gaps nem overlaps. Cada worker chama `render.py --start-frame/--frames`, para
evitar arredondamentos de segundos. As transições de entrada são calculadas
pelo próprio worker, que tem a linha temporal completa.

Uso:
    python3 build/render_parallel.py --jobs 4 --spec demo/seta-do-tempo.yaml \
        --timing build/audio/timing_neural.json \
        --out build/animatic_v06b_silent.mp4 --hw --crf 25
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))


def ffprobe_frames(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=nb_read_frames", "-of", "json", str(path)],
        check=True, capture_output=True, text=True).stdout
    return int(json.loads(out)["streams"][0]["nb_read_frames"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--spec", default="demo/seta-do-tempo.yaml")
    ap.add_argument("--timing", default="build/audio/timing_neural.json")
    ap.add_argument("--out", default="build/animatic_v06b_silent.mp4")
    ap.add_argument("--crf", type=int, default=25)
    ap.add_argument("--preset", default="veryfast")
    ap.add_argument("--hw", action="store_true")
    ap.add_argument("--keep-chunks", action="store_true")
    ap.add_argument("--seconds", type=float, default=0,
                    help="limitar o benchmark a N segundos (0 = filme todo)")
    args = ap.parse_args()

    if args.jobs < 1:
        raise SystemExit("--jobs tem de ser >= 1")
    spec_path = Path(args.spec)
    if not spec_path.is_absolute():
        spec_path = ROOT / spec_path
    sys.path.insert(0, str(ROOT / "build"))
    from demo import load_spec
    spec = load_spec(spec_path)
    fps = int(spec["demo"]["video"]["fps"])
    duration = args.seconds or float(spec["demo"]["duration"])
    total = int(round(duration * fps))
    if abs(total - duration * fps) > 1e-6:
        raise SystemExit("duração * fps não é inteira")

    def disp(p):
        """Caminho relativo à raiz quando possível; absoluto caso contrário."""
        try:
            return str(p.relative_to(ROOT))
        except ValueError:
            return str(p)

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.parent / ("_chunks_" + out.stem)
    tmp.mkdir(parents=True, exist_ok=True)

    bounds = [(i * total // args.jobs, (i + 1) * total // args.jobs)
              for i in range(args.jobs)]
    assert bounds[0][0] == 0 and bounds[-1][1] == total
    assert all(b[1] > b[0] for b in bounds)

    t0 = time.monotonic()
    procs = []
    for i, (a, b) in enumerate(bounds):
        chunk = tmp / f"chunk_{i:02d}.mp4"
        cmd = [sys.executable, str(ROOT / "build/render.py"),
               "--no-audio", "--start-frame", str(a), "--frames", str(b - a),
               "--crf", str(args.crf), "--preset", args.preset,
               "--timing", args.timing, "--spec", disp(spec_path),
               "--out", disp(chunk)]
        if args.hw:
            cmd.append("--hw")
        print(f"worker {i}: frames {a}..{b - 1} ({(b - a) / fps:.2f} s)", flush=True)
        procs.append((chunk, b - a, subprocess.Popen(cmd, cwd=str(ROOT))))

    for chunk, expected, proc in procs:
        rc = proc.wait()
        if rc != 0:
            raise SystemExit(f"worker falhou: {chunk.name} (rc={rc})")
        got = ffprobe_frames(chunk)
        if got != expected:
            raise SystemExit(f"{chunk.name}: {got} frames, esperados {expected}")

    list_file = tmp / "list.txt"
    list_file.write_text("".join(
        f"file '{p}'\n" for p, _, _ in procs), encoding="utf-8")

    concat = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
              "-i", str(list_file), "-c", "copy", "-movflags", "+faststart",
              str(out)]
    cp = subprocess.run(concat, cwd=str(ROOT))
    frames = ffprobe_frames(out) if cp.returncode == 0 else -1
    if cp.returncode != 0 or frames != total:
        # Fallback: re-encode com o filtro concat (segmentos com parâmetros
        # diferentes ou timestamps descontínuos).
        print("concat -c copy falhou ou perdeu frames; a re-codificar", file=sys.stderr)
        streams = "".join(f"[{i}:v]" for i in range(len(procs)))
        filt = streams + f"concat=n={len(procs)}:v=1:a=0[v]"
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for chunk, _, _ in procs:
            cmd += ["-i", str(chunk)]
        cmd += ["-filter_complex", filt, "-map", "[v]",
                "-c:v", "libx264", "-preset", args.preset,
                "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                "-r", str(fps), "-frames:v", str(total),
                "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, cwd=str(ROOT), check=True)
        frames = ffprobe_frames(out)
        if frames != total:
            raise SystemExit(f"concat com re-encode: {frames} frames, esperados {total}")

    elapsed = time.monotonic() - t0
    print(f"Render paralelo: {out.relative_to(ROOT)} — {frames} frames, "
          f"{elapsed:.1f}s, {frames / elapsed:.2f} fps, {args.jobs} jobs")
    if not args.keep_chunks:
        for chunk, _, _ in procs:
            chunk.unlink(missing_ok=True)
        list_file.unlink(missing_ok=True)
        try:
            tmp.rmdir()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
