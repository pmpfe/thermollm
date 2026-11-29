#!/usr/bin/env python3
"""Demo-engine mínimo para «A Seta do Tempo» (Fase 0).

Um único ficheiro YAML legível descreve o conteúdo e a intenção do filme;
o motor calcula os tempos, aplica defaults e produz a mesma estrutura
`SHOTS` que `build/render.py` já consome.

Comandos:
    python3 build/demo.py export            # timeline.py + GUIAO.md -> YAML
    python3 build/demo.py export --force    # sobrescreve um YAML editado
    python3 build/demo.py validate          # validação estrutural do YAML
    python3 build/demo.py validate --source # exige round-trip com timeline.SHOTS
    python3 build/demo.py resolve           # lockfile com defaults/tempos
    python3 build/demo.py build             # voz + áudio + render + mux
    python3 build/demo.py build --stills 3.0,63.0

O YAML é a fonte de verdade: `validate` não exige igualdade com `timeline.py`
(só `--source` o faz) e `build` passa `--spec` a todos os subprocessos.
Sem `--spec`, o renderizador continua a importar `timeline.py` (fallback).
"""

import argparse
import csv
import json
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import audio as A  # noqa: E402
import timeline as T  # noqa: E402

SPEC_PATH = ROOT / "demo/seta-do-tempo.yaml"
RESOLVED_PATH = ROOT / "build/demo.resolved.json"
ALLOWED_TRANS = {"cut", "dissolve", "paper", "wipe", "scale", "blur"}
TUPLE_KEYS = {"crop", "highlight", "pan"}
ASSET_KEYS = {"asset", "fac", "ghost"}


# ── utilitários ────────────────────────────────────────────────────────────
def hexcolor(rgb):
    return "#" + "".join(f"{int(v):02X}" for v in rgb)


def asset_id(filename):
    return re.sub(r"[^a-z0-9]+", "_", Path(filename).stem.lower()).strip("_")


def asset_usage():
    """Nome exacto usado por render.py para cada ficheiro (com/sem prefixo)."""
    used = {}

    def walk(value):
        if isinstance(value, dict):
            if value.get("asset"):
                used[Path(value["asset"]).name] = value["asset"]
            for v in value.values():
                walk(v)
        elif isinstance(value, str) and value.endswith((".jpg", ".png")):
            used[Path(value).name] = value

    for shot in T.SHOTS:
        for key in ("asset", "fac", "ghost"):
            if shot.get(key):
                walk(shot[key])
        for key in ("left", "right", "inset", "inset2"):
            walk(shot.get(key))
    return used


def asset_registry():
    """Lê a tabela de atribuição; devolve {id: {file, render, license, credit}}."""
    usage = asset_usage()
    out = {}
    with (ROOT / "assets/ATTRIBUTION.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            name = row["ficheiro"]
            ident = asset_id(name)
            render = usage.get(Path(name).name, name)
            out[ident] = {
                "file": name,
                # `render` redundante é omitido: os leitores usam
                # `meta.get("render", meta["file"])` (ver asset_maps/validate).
                **({} if render == name else {"render": render}),
                "license": row.get("licenca") or "ver ATTRIBUTION.csv",
                "credit": row.get("autor") or row.get("titulo") or "ver ATTRIBUTION.csv",
            }
    return out


def asset_maps(registry):
    by_file = {}
    by_id = {}
    for ident, meta in registry.items():
        by_file[meta["file"]] = ident
        by_file[meta.get("render", meta["file"])] = ident
        by_id[ident] = meta.get("render", meta["file"])
    return by_file, by_id


def encode(value, key=None, by_file=None):
    """Converte valores Python para YAML: tuplos -> listas, assets -> ids."""
    if isinstance(value, dict):
        return {k: encode(v, k, by_file) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [encode(v, None, by_file) for v in value]
    if key in ASSET_KEYS and isinstance(value, str) and by_file:
        return by_file.get(value, value)
    return value


def decode(value, key=None, by_id=None):
    """Converte valores YAML para a estrutura de timeline.py."""
    if isinstance(value, dict):
        return {k: decode(v, k, by_id) for k, v in value.items()}
    if isinstance(value, list):
        if key in TUPLE_KEYS:
            return tuple(decode(v, None, by_id) for v in value)
        return [decode(v, None, by_id) for v in value]
    if key in ASSET_KEYS and isinstance(value, str) and by_id:
        return by_id.get(value, value)
    return value


def effective_defaults(spec, kind):
    defaults = dict(spec.get("defaults", {}))
    defaults.pop("kinds", None)
    defaults.update(spec.get("defaults", {}).get("kinds", {}).get(kind, {}))
    return defaults


def shots_from_spec(spec):
    """Expande os planos do YAML para a estrutura exacta de timeline.SHOTS."""
    registry = spec.get("assets", {})
    _, by_id = asset_maps(registry)
    shots = []
    for raw in spec["shots"]:
        shot = decode(raw, None, by_id)
        for key, value in effective_defaults(spec, shot["kind"]).items():
            shot.setdefault(key, value)
        shots.append(shot)
    return shots


def design_section():
    import render as R

    return {
        "palette": {
            "paper": hexcolor(R.PAPER),
            "ink": hexcolor(R.INK),
            "gray": hexcolor(R.GRAY),
            "accent": hexcolor(R.ACCENT),
            "ivory": hexcolor(R.IVORY),
        },
        "fonts": {k: Path(v).name for k, v in R.FONTS.items()},
        "safe": {
            "sub_base": R.SUB_BASE,
            "sub_clear": R.SUB_CLEAR,
            "foot_y": R.FOOT_Y,
            "margin_x": 108,
        },
        "sizes": {
            "name": 31,
            "note": 21,
            "spoken_subtitle": 34,
            "footer": 13,
            "recap": 52,
        },
        # Contrato em build/perf_demo/design_keys.json: uma chave por variável
        # real de render.py (tal como palette/sizes), sem valores inventados.
        "typography": {k: getattr(R, var) for k, var in R._TYPE_VARS.items()},
        "layout": {k: getattr(R, var) for k, var in R._LAYOUT_VARS.items()},
    }


def default_section():
    # Só são removidos os campos que estão presentes em todos os planos
    # daquele kind (ou em todos os 44 planos, no caso dos globais).
    return {
        "trans": "dissolve",
        "trans_dur": 0.65,
        "sub": "dark",
        "kinds": {
            "title": {"sub": "none"},
            "question": {"sub": "none", "spec": True},
            "recap": {"sub": "none"},
            "statement": {"sub": "none"},
            "closing": {"sub": "none"},
            "arrow": {"sub": "none"},
            "clock": {"layout": "plate-left", "plate_h": 820},
            "dossier": {"plate_h": 540},
            "quote": {"foot": "trad. própria"},
        },
    }


def script_section():
    rows = A.parse_guide()
    out = []
    for r in rows:
        # Flags antes de `text`: assim uma fala com `spec`/`no_sub` não termina
        # com `., spec: true`, que é válido mas pouco legível em estilo flow.
        item = {"id": r["id"], "start": r["start"]}
        if r["id"] in T.SPEC_LINES:
            item["spec"] = True
        if r["id"] in T.NO_SUB:
            item["no_sub"] = True
        item["text"] = r["text"]
        out.append(item)
    return out


def make_spec():
    registry = asset_registry()
    by_file, _ = asset_maps(registry)
    defaults = default_section()
    shots = []
    for shot in T.SHOTS:
        eff = dict(defaults)
        eff.pop("kinds", None)
        eff.update(defaults.get("kinds", {}).get(shot["kind"], {}))
        item = {}
        for key, value in shot.items():
            if key in eff and value == eff[key]:
                continue
            item[key] = encode(value, key, by_file)
        shots.append(item)
    import voice_neural as V

    return {
        "demo": {
            "title": "A Seta do Tempo — notas sobre o limite das máquinas",
            "slug": "seta-do-tempo",
            "output": "deliver/inercia/termollm_1080p25.mp4",
            "silent_output": "build/animatic_v06_silent.mp4",
            "duration": float(T.TOTAL),
            "offset": float(T.OFFSET),
            "video": {"width": 1920, "height": 1080, "fps": 25,
                      "crf": 25, "preset": "veryfast"},
        },
        "design": design_section(),
        "audio": {
            "engine": "edge-tts",
            "voice": V.DEFAULT_VOICE,
            "rates": list(V.RATES),
            "reserve": "espeak-ng pt (-s 128 -p 44 -g 1)",
            "timing": "build/audio/timing_neural.json",
            "reserve_timing": "build/audio/timing.json",
            "ambient": "build/audio/ambient.wav",
            "target_lufs": -16,
            "true_peak_dbtp": -1.5,
        },
        "assets": registry,
        "defaults": defaults,
        "script": script_section(),
        "shots": shots,
    }


def path_in_root(path=None):
    """Caminho absoluto; relativos são interpretados a partir de ROOT."""
    path = Path(path) if path else SPEC_PATH
    return path if path.is_absolute() else ROOT / path


def display_path(path):
    try:
        return str(Path(path).relative_to(ROOT))
    except ValueError:
        return str(path)


def load_yaml(path=None):
    path = path_in_root(path)
    if not path.exists():
        raise SystemExit(f"YAML não encontrado: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_spec(path=None):
    return load_yaml(path)


# ── serialização compacta do YAML ───────────────────────────────────────────
# Mapas/listas de escalares curtos vão para estilo de fluxo numa só linha;
# estruturas maiores mantêm estilo de bloco. Duas larguras: a primeira decide
# o estilo, a segunda é o alvo de quebra do PyYAML (que pode exceder o alvo
# em poucos caracteres, daí folga até 140).
YAML_FLOW_WIDTH = 138
YAML_LINE_WIDTH = 120


@lru_cache(maxsize=None)
def _flow_scalar(value):
    """Representação textual de um escalar *em contexto de fluxo*.

    Em fluxo, o PyYAML entre aspas valores com `:` ou `,`; um dumper isolado
    não o faz, por isso pedimos a representação através de um mapa de um par.
    """
    if not isinstance(value, str):
        return str(value)
    dumped = yaml.safe_dump({"k": value}, allow_unicode=True,
                            default_flow_style=True, width=10 ** 9,
                            sort_keys=False).rstrip("\n")
    if dumped.startswith("{k: ") and dumped.endswith("}"):
        return dumped[4:-1]
    return value


def _flow_text(value, depth):
    """Texto em estilo de fluxo de `value`, ou None se não couber."""
    if isinstance(value, dict):
        if not value:
            text = "{}"
        else:
            parts = []
            for key, item in value.items():
                if not isinstance(key, str):
                    return None
                rendered = _flow_text(item, depth + 1)
                if rendered is None:
                    return None
                parts.append(f"{key}: {rendered}")
            text = "{ " + ", ".join(parts) + " }"
    elif isinstance(value, (list, tuple)):
        if not value:
            text = "[]"
        else:
            parts = []
            for item in value:
                rendered = _flow_text(item, depth + 1)
                if rendered is None:
                    return None
                parts.append(rendered)
            text = "[" + ", ".join(parts) + "]"
    elif isinstance(value, str) and "\n" in value:
        return None
    else:
        text = _flow_scalar(value)
    # `2 * depth` é uma estimativa conservadora da coluna de início.
    return text if len(text) + 2 * depth <= YAML_FLOW_WIDTH else None


class _CompactDumper(yaml.SafeDumper):
    """SafeDumper que escolhe flow style para coleções de escalares curtos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._depth = 0

    def represent_data(self, data):
        self._depth += 1
        try:
            return super().represent_data(data)
        finally:
            self._depth -= 1

    def represent_mapping(self, tag, mapping, flow_style=None):
        if flow_style is None:
            flow_style = _flow_text(mapping, self._depth) is not None
        return super().represent_mapping(tag, mapping, flow_style)

    def represent_sequence(self, tag, sequence, flow_style=None):
        if flow_style is None:
            flow_style = _flow_text(sequence, self._depth) is not None
        return super().represent_sequence(tag, sequence, flow_style)


def yaml_text(spec):
    """Serializa a spec no estilo compacto usado por `demo/seta-do-tempo.yaml`."""
    return yaml.dump(spec, Dumper=_CompactDumper, allow_unicode=True,
                     sort_keys=False, default_flow_style=False,
                     width=YAML_LINE_WIDTH)


def write_yaml(spec, path=None):
    path = path_in_root(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml_text(spec), encoding="utf-8")
    return path


def deep_diff(a, b, path=""):
    """Devolve a primeira diferença entre duas estruturas, ou None."""
    if type(a) is not type(b):
        return f"{path}: tipo {type(a).__name__} != {type(b).__name__}"
    if isinstance(a, dict):
        for key in sorted(set(a) | set(b)):
            if key not in a:
                return f"{path}.{key}: falta no original"
            if key not in b:
                return f"{path}.{key}: falta no YAML"
            d = deep_diff(a[key], b[key], f"{path}.{key}")
            if d:
                return d
        return None
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return f"{path}: comprimento {len(a)} != {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = deep_diff(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    if a != b:
        return f"{path}: {a!r} != {b!r}"
    return None


# ── comandos ───────────────────────────────────────────────────────────────
def cmd_export(args):
    spec = make_spec()
    text = yaml_text(spec)
    diff = deep_diff(T.SHOTS, shots_from_spec(spec))
    if diff:
        print("ERRO no round-trip:", diff, file=sys.stderr)
        return 1
    path = path_in_root(args.out)
    if path.exists() and path.read_text(encoding="utf-8") != text and not args.force:
        print(f"ERRO: {display_path(path)} difere do YAML gerado a partir de "
              "timeline.py; recusado sobrescrever sem --force", file=sys.stderr)
        return 1
    write_yaml(spec, args.out)
    print(f"YAML: {display_path(path)}")
    print(f"round-trip OK: {len(T.SHOTS)} planos, "
          f"{len(spec['script'])} falas, {len(spec['assets'])} assets")
    return 0


def cmd_validate(args):
    """Validação estrutural; `--source` acrescenta a comparação com timeline.py."""
    spec = load_spec(args.spec)
    problems = []

    def check(ok, msg):
        if not ok:
            problems.append(msg)

    shots = shots_from_spec(spec)
    demo = spec["demo"]
    duration = float(demo["duration"])
    offset = float(demo["offset"])

    # Números derivados da própria spec: só limites estruturais são fixos.
    check(len(shots) >= 1, f"spec sem planos ({len(shots)})")
    if shots:
        ids = [s["id"] for s in shots]
        check(len(ids) == len(set(ids)), "IDs de plano repetidos")
        check(all(s["end"] > s["start"] for s in shots),
              "plano com início posterior ao fim")
        check(all(shots[i]["end"] == shots[i + 1]["start"]
                  for i in range(len(shots) - 1)), "planos não contíguos")
        check(shots[0]["start"] == 0.0, "o primeiro plano não começa em 0")
        check(abs(shots[-1]["end"] - duration) < 1e-6,
              "o último plano não termina na duração declarada")
    check(duration > 0, "duração declarada deve ser positiva")
    check(offset >= 0, "offset não pode ser negativo")
    video = demo.get("video", {})
    for key in ("width", "height", "fps"):
        value = video.get(key)
        check(isinstance(value, (int, float)) and not isinstance(value, bool)
              and value > 0, f"vídeo.{key} deve ser positivo")

    check(all(s["trans"] in ALLOWED_TRANS for s in shots),
          "transição fora do conjunto permitido")
    check(all(0 < s.get("trans_dur", 0) <= 2 for s in shots),
          "trans_dur fora do intervalo (0, 2]")

    registry = spec.get("assets", {})
    registered = set()
    for meta in registry.values():
        registered.add(meta["file"])
        registered.add(meta.get("render", meta["file"]))

    def file_exists(name):
        candidates = [ROOT / "assets" / name, ROOT / "assets/raw" / name,
                      ROOT / "assets/derived" / name]
        return any(p.exists() for p in candidates)

    for shot in shots:
        for key in ("asset", "fac", "ghost"):
            name = shot.get(key)
            if not name:
                continue
            check(name in registered, f"{shot['id']}: asset não registado ({name})")
            check(file_exists(name), f"{shot['id']}: ficheiro não existe ({name})")
        for nested in ("left", "right", "inset", "inset2"):
            sub = shot.get(nested)
            if isinstance(sub, dict) and sub.get("asset"):
                name = sub["asset"]
                check(name in registered,
                      f"{shot['id']}.{nested}: asset não registado ({name})")
                check(file_exists(name),
                      f"{shot['id']}.{nested}: ficheiro não existe ({name})")

    for shot in shots:
        label = shot.get("label")
        if label is None:
            continue
        check(set(label) <= {"name", "note", "spec"},
              f"{shot['id']}: label com campos proibidos ({sorted(set(label) - {'name', 'note', 'spec'})})")
        check(bool(str(label.get("name", "")).strip()),
              f"{shot['id']}: label sem nome")
        if "note" in label:
            check(len(str(label["note"])) < 120,
                  f"{shot['id']}: nota do label demasiado longa")

    script = spec.get("script", [])
    check(len(script) >= 1, f"spec sem falas ({len(script)})")
    sids = [r["id"] for r in script]
    check(len(sids) == len(set(sids)), "IDs de fala repetidos")
    # Os conjuntos do guião só garantem que os IDs marcados existem no script;
    # não são impostos como lista fixa de falas `spec`/`no_sub`.
    for flag, marked in (("spec", T.SPEC_LINES), ("no_sub", T.NO_SUB)):
        missing = sorted(marked - set(sids))
        check(not missing,
              f"{flag}: IDs marcados no guião ausentes do script ({', '.join(missing)})")

    timing_lines = {}
    timing_path = path_in_root(spec["audio"]["timing"])
    if timing_path.exists():
        data = json.loads(timing_path.read_text(encoding="utf-8"))
        timing_lines = {r["id"]: r for r in data.get("lines", [])}
    for row in script:
        at = row["start"] + offset
        holder = [s["id"] for s in shots if s["start"] <= at < s["end"]]
        check(len(holder) == 1,
              f"{row['id']}: entrada ({at:.2f} s) não cai num único plano")
        check(bool(str(row.get("text", "")).strip()),
              f"{row['id']}: texto vazio")
        real = timing_lines.get(row["id"])
        if real:
            check(real["end"] + offset <= duration + 1e-6,
                  f"{row['id']}: fim da fala depois da duração declarada "
                  f"({duration:g} s)")

    source = getattr(args, "source", False)
    if source:
        diff = deep_diff(T.SHOTS, shots)
        check(diff is None, f"round-trip com timeline.SHOTS: {diff or 'OK'}")

    if problems:
        for msg in problems:
            print("  ✗", msg)
        print(f"{len(problems)} problema(s) encontrado(s)")
        return 1
    print(f"  ✓ YAML válido: {len(shots)} planos contíguos, {len(script)} falas, "
          "assets e transições OK")
    if source:
        print("  ✓ round-trip exacto com timeline.SHOTS")
    return 0


def cmd_resolve(args):
    spec = load_spec(args.spec)
    shots = shots_from_spec(spec)
    demo = spec["demo"]
    timing = ROOT / spec["audio"]["timing"]
    lines = []
    if timing.exists():
        data = json.loads(timing.read_text(encoding="utf-8"))
        for r in data["lines"]:
            lines.append({
                "id": r["id"],
                "start": round(r["start"] + demo["offset"], 3),
                "end": round(r["end"] + demo["offset"], 3),
                "rate": r.get("rate"),
                "text": r["text"],
            })
    resolved = {
        "spec": str(args.spec or SPEC_PATH.relative_to(ROOT)),
        "demo": demo,
        "design": spec["design"],
        "audio": spec["audio"],
        "defaults": spec["defaults"],
        "assets": spec["assets"],
        "lines": lines,
        "shots": shots,
    }
    out = RESOLVED_PATH
    out.write_text(json.dumps(resolved, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"lockfile: {out.relative_to(ROOT)} "
          f"({len(shots)} planos, {len(lines)} falas com tempos absolutos)")
    return 0


def cmd_build(args):
    rc = cmd_validate(args)
    if rc:
        return rc
    spec = load_spec(args.spec)
    demo = spec["demo"]
    spec_arg = display_path(path_in_root(args.spec))
    if not args.no_voice:
        subprocess.run([sys.executable, str(ROOT / "build/voice_neural.py"),
                        "--spec", spec_arg, "--force"], check=True)
    if not args.no_audio:
        subprocess.run([sys.executable, str(ROOT / "build/audio.py"),
                        "--spec", spec_arg, "--force"], check=True)
    silent = ROOT / demo["silent_output"]
    print("Render silencioso:", display_path(silent))
    if args.jobs > 1:
        cmd = [sys.executable, str(ROOT / "build/render_parallel.py"),
               "--jobs", str(args.jobs), "--spec", spec_arg,
               "--timing", spec["audio"]["timing"],
               "--out", str(silent.relative_to(ROOT)),
               "--crf", str(demo["video"]["crf"]),
               "--preset", demo["video"]["preset"]]
        if args.hw:
            cmd.append("--hw")
        if args.stills:
            raise SystemExit("--stills com --jobs > 1: usar jobs 1")
    else:
        cmd = [sys.executable, str(ROOT / "build/render.py"),
               "--spec", spec_arg, "--no-audio",
               "--timing", spec["audio"]["timing"],
               "--out", str(silent.relative_to(ROOT))]
        if args.hw:
            cmd.append("--hw")
        cmd += ["--crf", str(demo["video"]["crf"]),
                "--preset", demo["video"]["preset"]]
        if args.stills:
            cmd += ["--stills", args.stills]
    subprocess.run(cmd, check=True)
    if args.stills:
        return 0
    out = ROOT / demo["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(silent), "-i", str(ROOT / "build/audio/final_neural.wav"),
        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
        "-b:a", "192k", "-shortest", str(out),
    ], check=True)
    print("Entrega:", out.relative_to(ROOT))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("export", help="gera o YAML a partir de timeline.py + GUIAO.md")
    p.add_argument("--out", default=str(SPEC_PATH.relative_to(ROOT)))
    p.add_argument("--force", action="store_true",
                   help="sobrescreve mesmo que o destino tenha sido editado")
    p.set_defaults(func=cmd_export)
    p = sub.add_parser("validate", help="validação estrutural do YAML")
    p.add_argument("--spec", default=str(SPEC_PATH.relative_to(ROOT)))
    p.add_argument("--source", action="store_true",
                   help="exige também round-trip exacto com timeline.SHOTS")
    p.set_defaults(func=cmd_validate)
    p = sub.add_parser("resolve", help="escreve build/demo.resolved.json")
    p.add_argument("--spec", default=str(SPEC_PATH.relative_to(ROOT)))
    p.set_defaults(func=cmd_resolve)
    p = sub.add_parser("build", help="voz + áudio + render + mux")
    p.add_argument("--spec", default=str(SPEC_PATH.relative_to(ROOT)))
    p.add_argument("--stills", default="")
    p.add_argument("--jobs", type=int, default=1,
                   help="workers paralelos (render_parallel.py); 1 = sequencial")
    p.add_argument("--hw", action="store_true")
    p.add_argument("--no-voice", action="store_true")
    p.add_argument("--no-audio", action="store_true")
    p.set_defaults(func=cmd_build)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
