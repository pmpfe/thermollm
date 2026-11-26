#!/usr/bin/env python3
"""Verificação final do render: duração, resolução, fps e loudness."""

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="build/animatic_v0.mp4")
    args = ap.parse_args()
    path = ROOT / args.video

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames:format=duration,size",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(probe.stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    dur = float(info["format"]["duration"])

    loud = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr
    i = re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", loud, flags=re.M)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", loud)

    print("Ficheiro:", path.relative_to(ROOT))
    print(f"Vídeo: {v['codec_name']} {v['width']}×{v['height']} {v['r_frame_rate']} fps, {v['nb_frames']} quadros")
    print(f"Áudio: {a['codec_name']}, {dur:.3f} s")
    print(f"Loudness integrada: {i[-1] if i else '?'} LUFS · pico: {peak[-1] if peak else '?'} dBFS")
    print(f"Tamanho: {int(info['format']['size']) / 1e6:.1f} MB")

    ok = (dur <= 300 and v["width"] == 1920 and v["height"] == 1080
          and v["r_frame_rate"] == "25/1")
    print("RESULTADO:", "OK" if ok else "FALHOU")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
