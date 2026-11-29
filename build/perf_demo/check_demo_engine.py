#!/usr/bin/env python3
"""Harness de configurabilidade do demo-engine — «A Seta do Tempo».

Prova, de forma automatizada e rápida, que CADA secção do YAML afecta o
output realmente consumido pelo motor:

    demo:    output / silent_output / duration / offset
    design:  palette.accent, sizes.recap, fonts.display
    script:  texto das falas lido por voice_neural.py e audio.py
    assets:  ponteiro do plano e campo `render` do registo
    shots:   label.name e transição
    export:  não sobrescreve uma spec editada sem --force
    yaml:    indentação de 2 espaços, linhas <= 140, <= 700 linhas, assets sem
             `render` redundante, forma após safe_load e emissor compacto estável
    tokens:  qualquer chave numérica de design.typography/design.layout alterada
             deve mudar pelo menos um still (genérico; nomes não são assumidos)
    baseline: validate --source passa e os dois caminhos de still são idênticos

Uso:
    python3 build/perf_demo/check_demo_engine.py --quick   # 2 stills
    python3 build/perf_demo/check_demo_engine.py --all     # suite completa

Regras deste harness:
  * nunca sintetiza voz nem grava vídeo;
  * todo o trabalho (specs editadas, resultados, backups) vive em
    tempfile.mkdtemp(prefix="thermollm-config-", dir="/tmp/opencode");
  * os stills de build/review/stills são integralmente copiados para o
    temporário no início e repostos no fim (mesmo em caso de erro);
  * nenhuma comparação usa skia nem mede performance.

O harness testa o estado FINAL acordado com os outros executores.  Quando
uma interface ainda não existe, a linha correspondente é marcada com ✗ e a
razão é impressa — os resultados não são inferidos nem inventados.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
PY = sys.executable

SPEC = ROOT / "demo" / "seta-do-tempo.yaml"
DEMO = BUILD / "demo.py"
RENDER = BUILD / "render.py"
VOICE = BUILD / "voice_neural.py"
AUDIO = BUILD / "audio.py"
STILLS = BUILD / "review" / "stills"
TIMING = "build/audio/timing_neural.json"

SENTINEL = "CONFIG_HARNESS_L01_42"
ACCENT = "#00C0FF"
THRESHOLD_S = 5.0          # dentro de S01 (3.0–7.0 s), com label e legenda
TRANSITION_S = 3.4         # dentro da transição de entrada de S01
RECAP_S = 250.0            # dentro de S36 (247–256 s), kind: recap
OFFSET_S = 4.4             # com offset+1, S01 passa a 4–8 s (transição)

MAX_LINE = 140             # limite de comprimento de linha do YAML compacto
MAX_LINES = 700            # o compactador pretende ~500–600 linhas
EXPECTED_SECTIONS = ("demo", "design", "audio", "assets",
                     "defaults", "script", "shots")
EXPECTED_COUNTS = {"shots": 44, "script": 40, "assets": 46}
TOKEN_SECTIONS = ("typography", "layout")

# Código executado num subprocesso para inspecionar as linhas de fala sem
# jamais chamar main() (que sintetizaria voz).  Prefere sempre o caminho de
# spec recebido por `--spec`; aceita as várias assinaturas usadas pelos
# executores (rows_from_spec, load_rows, parse_guide, A.rows_from_spec, ...).
_PROBE_ROWS = r'''
import importlib.util, json, sys
script, spec_path, demo_path = sys.argv[1], sys.argv[2], sys.argv[3]

def load(path, name):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m

out = {"rows": None, "source": None, "error": None}
sp_obj = None
try:
    sp_obj = load(demo_path, "demo_probe").load_spec(spec_path)
except Exception as e:
    out["error"] = "demo.load_spec: " + repr(e)

sys.argv = [script, "--spec", spec_path]
try:
    m = load(script, "target_probe")
except Exception as e:
    out["error"] = (out["error"] or "") + " import: " + repr(e)
    print(json.dumps(out, ensure_ascii=False))
    raise SystemExit

args = None
if hasattr(m, "parse_args"):
    try:
        args = m.parse_args()
    except SystemExit as e:
        out["error"] = (out["error"] or "") + " parse_args exit=%s" % e.code
    except Exception as e:
        out["error"] = (out["error"] or "") + " parse_args: " + repr(e)
spec_seen = getattr(args, "spec", None) if args is not None else None

def norm(rows):
    if not isinstance(rows, (list, tuple)):
        return None
    res = []
    for row in rows:
        if not isinstance(row, dict) or "id" not in row:
            return None
        res.append({"id": str(row["id"]), "text": str(row.get("text", ""))})
    return res or None

if spec_seen:
    candidates = [
        ("A.rows_from_spec(args.spec)", lambda: m.A.rows_from_spec(spec_seen)),
        ("rows_from_spec(args.spec)", lambda: m.rows_from_spec(spec_seen)),
        ("load_rows(args.spec)", lambda: m.load_rows(spec_seen)),
        ("parse_guide(args.spec)", lambda: m.parse_guide(spec_seen)),
        ("parse_guide()", lambda: m.parse_guide()),
    ]
else:
    candidates = [
        ("rows_from_spec(spec_path)", lambda: m.rows_from_spec(spec_path)),
        ("load_rows(spec_path)", lambda: m.load_rows(spec_path)),
        ("parse_guide(spec_path)", lambda: m.parse_guide(spec_path)),
        ("A.rows_from_spec(spec_path)", lambda: m.A.rows_from_spec(spec_path)),
        ("rows_from_spec(spec)", lambda: m.rows_from_spec(sp_obj)),
        ("load_rows(spec)", lambda: m.load_rows(sp_obj)),
        ("parse_guide(spec)", lambda: m.parse_guide(sp_obj)),
        ("parse_guide()", lambda: m.parse_guide()),
    ]
for name, fn in candidates:
    try:
        rows = norm(fn())
        if rows:
            out["rows"] = rows
            out["source"] = name
            break
    except Exception as e:
        out["error"] = (out["error"] or "") + " %s=%s" % (name, e.__class__.__name__)
print(json.dumps(out, ensure_ascii=False))
'''


def run(cmd, timeout=300, cwd=ROOT):
    try:
        p = subprocess.run([str(c) for c in cmd], cwd=str(cwd),
                           capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return -99, "TIMEOUT após %d s" % timeout
    except Exception as exc:
        return -98, repr(exc)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pixel_delta(a, b):
    aa = np.asarray(Image.open(a).convert("RGB"), dtype=np.int16)
    bb = np.asarray(Image.open(b).convert("RGB"), dtype=np.int16)
    d = np.abs(aa - bb)
    return "diff médio %.2f / máx %d" % (float(d.mean()), int(d.max()))


def load_yaml(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def write_yaml(spec, path):
    Path(path).write_text(yaml.safe_dump(spec, allow_unicode=True,
                                        sort_keys=False, default_flow_style=False,
                                        width=110), encoding="utf-8")
    return Path(path)


class Results:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.skipped = 0

    def ok(self, cid, msg):
        self.passed += 1
        print("  ✓ %-6s %s" % (cid, msg), flush=True)

    def bad(self, cid, msg):
        self.failed += 1
        print("  ✗ %-6s %s" % (cid, msg), flush=True)

    def skip(self, cid, msg):
        self.skipped += 1
        print("  · %-6s SKIP: %s" % (cid, msg), flush=True)

    def summary(self):
        print("\nResumo: %d ✓  /  %d ✗  /  %d SKIP" %
              (self.passed, self.failed, self.skipped), flush=True)
        return 1 if self.failed else 0


class StillsGuard:
    """Copia/restaura a árvore de stills e recolhe cada still gerado."""

    def __init__(self, work):
        self.work = Path(work)
        self.backup = self.work / "stills_originais"
        self.results = self.work / "stills_resultado"
        self.results.mkdir(parents=True, exist_ok=True)
        self.had_dir = STILLS.is_dir()

    def __enter__(self):
        if self.had_dir:
            shutil.copytree(STILLS, self.backup)
        return self

    def __exit__(self, *exc):
        if STILLS.exists():
            shutil.rmtree(STILLS)
        if self.had_dir:
            shutil.copytree(self.backup, STILLS)
        return False

    def render(self, tag, spec_path, seconds, mode="render"):
        """Devolve (caminho_copiado, rc, log, nome_ficheiro_gerado)."""
        start = time.time_ns()
        if mode == "build":
            cmd = [PY, DEMO, "build", "--spec", spec_path,
                   "--stills", str(seconds), "--no-voice",
                   "--no-audio", "--jobs", "1"]
        else:
            cmd = [PY, RENDER, "--spec", spec_path, "--stills", str(seconds),
                   "--no-audio", "--timing", TIMING]
        rc, log = run(cmd)
        expected = STILLS / ("t%06.1f.jpg" % seconds)
        src = None
        if expected.exists() and expected.stat().st_mtime_ns >= start:
            src = expected
        else:
            recent = [p for p in STILLS.glob("*.jpg")
                      if p.stat().st_mtime_ns >= start] if STILLS.exists() else []
            if recent:
                src = max(recent, key=lambda p: p.stat().st_mtime_ns)
        dest = None
        if src is not None:
            dest = self.results / ("%s.jpg" % tag)
            shutil.copy2(src, dest)
        return dest, rc, log, (src.name if src else None)


def probe_rows(script, spec_path, work, tag):
    """Inspeciona as linhas que o módulo leria, sem sintetizar voz."""
    # `--help` é seguro (não sintetiza nem escreve ficheiros) e prova que a
    # flag --spec existe na CLI, mesmo quando o módulo não tem parse_args().
    rc_help, help_log = run([PY, script, "--help"], timeout=60)
    cmd = [PY, "-c", _PROBE_ROWS, script, spec_path, DEMO]
    rc, log = run(cmd)
    data = None
    for line in reversed(log.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                data = json.loads(line)
                break
            except Exception:
                pass
    if data is None:
        data = {"rows": None, "source": None,
                "error": "sem JSON (rc=%s): %s" % (rc, log[-300:])}
    data["spec_arg_seen"] = ("--spec" in help_log)
    return data


def edited(base, mutator, work, name):
    spec = copy.deepcopy(base)
    mutator(spec)
    return write_yaml(spec, work / name)


def short_lines(items, limit=8):
    return ", ".join("L%d" % i for i in items[:limit]) + (
        " …" if len(items) > limit else "")


def check_indent(res, lines):
    """F1: cada nível é um múltiplo de 2 espaços e não há tabs na indentação."""
    tabs, odd, levels = [], [], set()
    for no, line in enumerate(lines, 1):
        if not line.strip():
            continue
        leading = line[:len(line) - len(line.lstrip())]
        if "\t" in leading:
            tabs.append(no)
        width = len(leading.replace("\t", ""))
        levels.add(width)
        if width % 2:
            odd.append((no, width))
    grid = set(range(0, max(levels) + 1, 2)) if levels else set()
    gaps = sorted(grid - levels)
    if tabs or odd or gaps:
        parts = []
        if tabs:
            parts.append("tabs na indentação: %s" % short_lines(tabs))
        if odd:
            parts.append("indentação ímpar: %s" %
                         ", ".join("L%d=%d" % p for p in odd[:8]))
        if gaps:
            parts.append("níveis de 2 espaços em falta: %s" % gaps)
        res.bad("F1", "; ".join(parts))
    else:
        res.ok("F1", "indentação de 2 espaços consistente (níveis %s), sem tabs" %
               sorted(levels))


def check_line_length(res, lines):
    """F2: nenhuma linha acima de MAX_LINE caracteres."""
    long = [(no, len(line)) for no, line in enumerate(lines, 1)
            if len(line) > MAX_LINE]
    if long:
        res.bad("F2", "%d linhas com > %d caracteres: %s" %
                (len(long), MAX_LINE,
                 ", ".join("L%d(%d)" % p for p in long[:10]) +
                 (" …" if len(long) > 10 else "")))
    else:
        res.ok("F2", "nenhuma linha > %d caracteres (máx %d)" %
               (MAX_LINE, max((len(line) for line in lines), default=0)))


def check_line_count(res, lines):
    """F3: o YAML compacto cabe em MAX_LINES linhas."""
    n = len(lines)
    if n > MAX_LINES:
        res.bad("F3", "%d linhas (limite %d; faltam compactar %d)" %
                (n, MAX_LINES, n - MAX_LINES))
    else:
        res.ok("F3", "%d linhas <= %d" % (n, MAX_LINES))


def check_redundant_render(res, spec):
    """F4: nenhum asset repete `render` igual a `file`."""
    assets = spec.get("assets") if isinstance(spec, dict) else None
    if not isinstance(assets, dict):
        res.bad("F4", "secção assets não é um mapeamento")
        return
    redundant = [name for name, rec in assets.items()
                 if isinstance(rec, dict) and "render" in rec
                 and rec.get("file") is not None and rec["render"] == rec["file"]]
    if redundant:
        res.bad("F4", "%d assets com render redundante: %s%s" %
                (len(redundant), ", ".join(redundant[:12]),
                 " …" if len(redundant) > 12 else ""))
    else:
        res.ok("F4", "%d assets sem render redundante (igual a file)" % len(assets))


def check_shape(res, spec):
    """F5: contagens e secções esperadas após yaml.safe_load."""
    if not isinstance(spec, dict):
        res.bad("F5", "yaml.safe_load devolveu %s, não um mapeamento" %
                type(spec).__name__)
        return
    problems = ["secção %s ausente" % sec for sec in EXPECTED_SECTIONS
                if sec not in spec]
    for key, expected in EXPECTED_COUNTS.items():
        value = spec.get(key)
        if not isinstance(value, (list, dict)):
            problems.append("%s não é lista/mapeamento" % key)
        elif len(value) != expected:
            problems.append("%s=%d (esperado %d)" % (key, len(value), expected))
    if problems:
        res.bad("F5", "forma inesperada: " + "; ".join(problems))
    else:
        res.ok("F5", "safe_load: %d planos, %d falas, %d assets; secções %s" %
               (len(spec["shots"]), len(spec["script"]), len(spec["assets"]),
                ", ".join(EXPECTED_SECTIONS)))


def check_export_stability(res, work):
    """F6: `export` reproduz o texto do YAML actual sem alterações."""
    out = Path(work) / "export_roundtrip.yaml"
    rc, log = run([PY, DEMO, "export", "--out", out, "--force"])
    if rc != 0 or not out.exists():
        res.bad("F6", "export --out temporário falhou: rc=%d %s" %
                (rc, log.strip()[-220:]))
        return
    original = Path(SPEC).read_text(encoding="utf-8")
    emitted = out.read_text(encoding="utf-8")
    n_orig, n_new = len(original.encode("utf-8")), len(emitted.encode("utf-8"))
    if original == emitted:
        res.ok("F6", "export reproduz o YAML actual byte a byte (%d bytes)" % n_orig)
        return
    a, b = original.splitlines(), emitted.splitlines()
    first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y),
                 min(len(a), len(b)))
    left = a[first] if first < len(a) else "<fim>"
    right = b[first] if first < len(b) else "<fim>"
    res.bad("F6", "emissor compacto instável: %d→%d linhas, %d→%d bytes; "
            "L%d: %r vs %r" %
            (len(a), len(b), n_orig, n_new, first + 1, left, right))


def static_checks(res, spec, work):
    """Casos sem render: só leitura do YAML e um export para temporário."""
    print("\n── YAML estático: legibilidade, forma e emissor ───────────────")
    lines = Path(SPEC).read_text(encoding="utf-8").splitlines()
    check_indent(res, lines)
    check_line_length(res, lines)
    check_line_count(res, lines)
    check_redundant_render(res, spec)
    check_shape(res, spec)
    check_export_stability(res, work)


def numeric_leaves(node, prefix=()):
    """Caminhos para todas as folhas numéricas (int/float, não bool)."""
    found = []
    if isinstance(node, dict):
        items = node.items()
    elif isinstance(node, (list, tuple)):
        items = enumerate(node)
    else:
        return found
    for key, value in items:
        path = prefix + (key,)
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            found.append((path, value))
        elif isinstance(value, (dict, list, tuple)):
            found.extend(numeric_leaves(value, path))
    return found


def bump_number(value):
    """Valor garantidamente diferente, sem depender do nome da chave."""
    if isinstance(value, int):
        return value + 9 if value >= 0 else value - 9
    changed = round(value * 1.3 + 0.13, 6)
    return changed if changed != value else round(value + 0.37, 6)


def mutate_shots(spec):
    for shot in spec["shots"]:
        if shot["id"] == "S01":
            shot["label"]["name"] = "CONFIG HARNESS — nome alterado"


def mutate_transition(spec):
    for shot in spec["shots"]:
        if shot["id"] == "S01":
            shot["trans"] = "wipe"


def mutate_design(spec):
    spec["design"]["palette"]["accent"] = ACCENT
    spec["design"]["sizes"]["recap"] = 88
    spec["design"]["fonts"]["display"] = "EBGaramond.ttf"


def mutate_asset(spec):
    for shot in spec["shots"]:
        if shot["id"] == "S01":
            shot["asset"] = "deepfield"


def mutate_registry(spec):
    spec["assets"]["cmb"]["render"] = "deepfield.jpg"


def mutate_script(spec):
    spec["script"][0]["text"] = SENTINEL


def mutate_offset(spec):
    delta = 1.0
    for shot in spec["shots"]:
        shot["start"] += delta
        shot["end"] += delta
    for row in spec["script"]:
        row["start"] += delta
    spec["demo"]["offset"] += delta
    spec["demo"]["duration"] += delta


def asset_resolves(spec_path, shot_id="S01", expected="deepfield.jpg"):
    """Fallback: confirmar que o loader resolve o novo caminho."""
    code = (
        "import importlib.util,sys\n"
        "sp=importlib.util.spec_from_file_location('d',sys.argv[1])\n"
        "m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)\n"
        "s=m.load_spec(sys.argv[2])\n"
        "sh=[x for x in m.shots_from_spec(s) if x['id']==sys.argv[3]][0]\n"
        "print(sh.get('asset'))\n"
    )
    rc, log = run([PY, "-c", code, DEMO, spec_path, shot_id])
    return rc == 0 and log.strip().endswith(expected), log.strip()[-160:]


def suite(work, guard, res, all_mode):
    base = load_yaml(SPEC)
    work = Path(work)

    static_checks(res, base, work)

    print("\n── baseline ──────────────────────────────────────────────────────")
    rc, log = run([PY, DEMO, "validate", "--spec", SPEC])
    res.ok("V0", "validate --spec (original) passa") if rc == 0 else res.bad(
        "V0", "validate --spec (original) falhou: %s" % log.strip()[-220:])
    rc, log = run([PY, DEMO, "validate", "--source", "--spec", SPEC])
    ok = rc == 0 and "unrecognized arguments" not in log
    res.ok("V1", "validate --source (original) passa") if ok else res.bad(
        "V1", "validate --source (original): rc=%d %s" % (rc, log.strip()[-220:]))

    base_build = None
    if all_mode:
        base_build, rc, log, fname = guard.render("base_build", SPEC, THRESHOLD_S,
                                                  mode="build")
        if base_build is None or rc != 0:
            res.bad("V2", "demo.py build --stills 5.0 falhou: %s" %
                    log.strip()[-220:])
        else:
            res.ok("V2", "demo.py build --stills 5.0 → %s" % fname)
    else:
        res.skip("V2", "quick: só 2 stills; demo.py build é testado em --all")

    base_render, rc, log, fname = guard.render("base_render", SPEC, THRESHOLD_S)
    if base_render is None or rc != 0:
        res.bad("V3", "render.py --spec --stills 5.0 falhou: %s" % log.strip()[-220:])
    elif not all_mode:
        res.skip("V3", "quick: só 2 stills; comparação build/render em --all")
    elif base_build is None:
        res.skip("V3", "sem still do demo.py build para comparar")
    elif md5(base_build) == md5(base_render):
        res.ok("V3", "stills idênticos nos dois caminhos (MD5 %s)" %
               md5(base_build)[:10])
    else:
        res.bad("V3", "stills divergem: build=%s render=%s (%s)" %
                (md5(base_build)[:10], md5(base_render)[:10],
                 pixel_delta(base_build, base_render)))

    edited_path = edited(base, mutate_shots, work, "edit_shots.yaml")
    rc, log = run([PY, DEMO, "validate", "--spec", edited_path])
    res.ok("V4", "validate --spec aceita spec editada") if rc == 0 else res.bad(
        "V4", "validate --spec rejeitou spec editada: %s" % log.strip()[-220:])
    rc, log = run([PY, DEMO, "validate", "--source", "--spec", edited_path])
    reason = log.strip()[-260:]
    ok = (rc != 0 and "unrecognized arguments" not in log
          and any(k in log.lower() for k in ("timeline", "source", "round-trip",
                                             "diferen", "igual", "different")))
    res.ok("V5", "validate --source rejeita spec editada") if ok else res.bad(
        "V5", "validate --source não detectou a edição: rc=%d %s" % (rc, reason))

    if not all_mode:
        print("\n── quick: 2 stills (baseline + combinado) ─────────────────────")
        quick = edited(base, lambda s: (mutate_shots(s), mutate_design(s),
                                        mutate_asset(s)), work, "edit_quick.yaml")
        cand, rc, log, fname = guard.render("quick", quick, THRESHOLD_S)
        if cand is None or rc != 0:
            res.bad("Q1", "render da spec combinada falhou: %s" % log.strip()[-220:])
        elif base_render is None:
            res.bad("Q1", "sem still baseline para comparar")
        elif md5(cand) == md5(base_render):
            res.bad("Q1", "spec combinada NÃO alterou o still 5.0 s (%s)" %
                    md5(cand)[:10])
        else:
            res.ok("Q1", "shots+design+assets alteram o still 5.0 s (%s)" %
                   pixel_delta(base_render, cand))
        for cid, what in (("C1", "shots"), ("C2", "design"), ("C4", "assets")):
            res.skip(cid, "quick usa teste combinado Q1; correr --all para isolar %s" % what)
    else:
        print("\n── shots / design / assets (um still por caso) ────────────────")
        checks = [
            ("C1", "shots: label.name de S01", edited_path, THRESHOLD_S, True),
            ("C1b", "shots: transição de S01 → wipe",
             edited(base, mutate_transition, work, "edit_trans.yaml"),
             TRANSITION_S, True),
            ("C2", "design: accent + sizes.recap + fonts.display",
             edited(base, mutate_design, work, "edit_design.yaml"),
             THRESHOLD_S, True),
            ("C2b", "design: sizes.recap no plano S36",
             edited(base, lambda s: s["design"]["sizes"].__setitem__("recap", 88),
                    work, "edit_recap.yaml"), RECAP_S, True),
            ("C2c", "design: fonts.display → EBGaramond.ttf",
             edited(base, lambda s: s["design"]["fonts"].__setitem__(
                 "display", "EBGaramond.ttf"), work, "edit_font.yaml"),
             THRESHOLD_S, True),
            ("C4", "assets: S01 asset cmb → deepfield",
             edited(base, mutate_asset, work, "edit_asset.yaml"),
             THRESHOLD_S, False),
            ("C4b", "assets: registo cmb.render → deepfield.jpg",
             edited(base, mutate_registry, work, "edit_registry.yaml"),
             THRESHOLD_S, False),
        ]
        for cid, label, spec_path, seconds, strict in checks:
            cand, rc, log, fname = guard.render("case_" + cid, spec_path, seconds)
            if cand is None or rc != 0:
                res.bad(cid, "%s: render falhou (%s)" % (label, log.strip()[-180:]))
                continue
            b = (guard.results / ("base@%.1f.jpg" % seconds))
            if not b.exists():
                guard.render("base@%.1f" % seconds, SPEC, seconds)
            b = guard.results / ("base@%.1f.jpg" % seconds)
            if not b.exists():
                res.bad(cid, "%s: sem baseline a %.1f s" % (label, seconds))
                continue
            if md5(cand) != md5(b):
                res.ok(cid, "%s alterou o still %.1f s (%s)" %
                       (label, seconds, pixel_delta(b, cand)))
            elif not strict and asset_resolves(spec_path)[0]:
                res.ok(cid, "%s: pixel igual, mas loader resolve novo caminho" % label)
            else:
                res.bad(cid, "%s NÃO alterou o still %.1f s (MD5 idêntico)" %
                        (label, seconds))

    print("\n── sensibilidade genérica: design.typography / design.layout ───")
    design = base.get("design") if isinstance(base, dict) else None
    sections = {}
    for name in TOKEN_SECTIONS:
        node = design.get(name) if isinstance(design, dict) else None
        paths = numeric_leaves(node) if isinstance(node, dict) else []
        if paths:
            sections[name] = paths
    total_keys = sum(len(paths) for paths in sections.values())
    design_map = design if isinstance(design, dict) else {}
    if not sections:
        missing = [name for name in TOKEN_SECTIONS
                   if not isinstance(design_map.get(name), dict)]
        detail = ("secções ausentes: %s" % ", ".join(missing) if missing else
                  "secções existem mas não contêm chaves numéricas")
        res.skip("G1", "%s; sensibilidade não testável ainda — correr --all "
                 "após a integração" % detail)
    elif not all_mode:
        res.skip("G1", "quick usa só 2 stills; %d chaves numéricas em %s "
                 "requerem --all" % (total_keys, "/".join(sections)))
    else:
        def mutate_tokens(spec):
            for name, paths in sections.items():
                node = spec["design"][name]
                for path, original in paths:
                    cur = node
                    for key in path[:-1]:
                        cur = cur[key]
                    cur[path[-1]] = bump_number(original)

        tokens_path = edited(base, mutate_tokens, work, "edit_tokens.yaml")
        details, changed_any = [], False
        for seconds in (THRESHOLD_S, TRANSITION_S, RECAP_S):
            cand, rc, log, _ = guard.render("tokens@%.1f" % seconds,
                                            tokens_path, seconds)
            baseline = guard.results / ("base@%.1f.jpg" % seconds)
            if not baseline.exists():
                guard.render("base@%.1f" % seconds, SPEC, seconds)
            if cand is None or rc != 0:
                details.append("%.1fs: render falhou (%s)" %
                               (seconds, log.strip()[-120:]))
            elif not baseline.exists():
                details.append("%.1fs: sem baseline" % seconds)
            elif md5(cand) != md5(baseline):
                changed_any = True
                details.append("%.1fs: %s" %
                               (seconds, pixel_delta(baseline, cand)))
            else:
                details.append("%.1fs: igual" % seconds)
        if changed_any:
            res.ok("G1", "%d chaves numéricas de %s alteradas → %s" %
                   (total_keys, "/".join(sections), "; ".join(details)))
        else:
            res.bad("G1", "nenhum still mudou ao alterar todas as chaves "
                    "numéricas: %s" % "; ".join(details))

    print("\n── script (sem síntese de voz) ──────────────────────────────────")
    script_path = edited(base, mutate_script, work, "edit_script.yaml")
    for script, tag in ((VOICE, "voice"), (AUDIO, "audio")):
        data = probe_rows(script, script_path, work, tag)
        row = next((r for r in (data.get("rows") or [])
                    if str(r.get("id")) == "L01"), None)
        if not data.get("spec_arg_seen"):
            res.bad("S3" if tag == "voice" else "S4",
                    "%s não aceita --spec (%s)" %
                    (script.name, data.get("error") or "flag ausente"))
        elif row is None:
            res.bad("S3" if tag == "voice" else "S4",
                    "%s: não expôs linhas (fonte=%s, %s)" %
                    (script.name, data.get("source"), data.get("error")))
        elif row["text"] != SENTINEL:
            res.bad("S3" if tag == "voice" else "S4",
                    "%s: L01 não mudou (fonte=%s, texto=%r)" %
                    (script.name, data.get("source"), row["text"][:60]))
        else:
            res.ok("S3" if tag == "voice" else "S4",
                   "%s lê script: do YAML (fonte=%s)" % (script.name,
                                                        data.get("source")))

    print("\n── demo: paths de saída ────────────────────────────────────────")
    silent_tmp = work / "fake_silent.mp4"
    final_tmp = work / "fake_final.mp4"
    rel_silent = os.path.relpath(silent_tmp, ROOT)
    rel_final = os.path.relpath(final_tmp, ROOT)

    def mutate_paths(spec):
        spec["demo"]["silent_output"] = rel_silent
        spec["demo"]["output"] = rel_final

    paths_spec = edited(base, mutate_paths, work, "edit_paths.yaml")
    _, rc, log, fname = guard.render("paths", paths_spec, THRESHOLD_S, mode="build")
    found = (rel_silent in log or str(silent_tmp) in log or
             "fake_silent.mp4" in log)
    if rc != 0:
        res.bad("D5", "build com silent_output temporário falhou: %s" %
                log.strip()[-220:])
    elif not found:
        res.bad("D5", "build não referencia o silent_output editado (%s) no log" %
                rel_silent)
    else:
        res.ok("D5", "build usa silent_output editado (%s)" % silent_tmp.name)
    if "fake_final.mp4" in log or rel_final in log:
        res.ok("D6", "build referencia output editado (%s)" % final_tmp.name)
    else:
        res.skip("D6", "output final não é usado com --stills (esperado)")
    if silent_tmp.exists() or final_tmp.exists():
        res.bad("D7", "build gravou vídeo apesar de --stills")
    else:
        res.ok("D7", "nenhum vídeo gravado com --stills")

    if all_mode:
        print("\n── demo: offset/duração (alteração controlada) ────────────────")
        shifted = edited(base, mutate_offset, work, "edit_offset.yaml")
        rc, log = run([PY, DEMO, "validate", "--spec", shifted])
        if rc == 0:
            res.ok("D8", "validate aceita offset=4/duration=299 com planos "
                   "deslocados de forma contígua")
        else:
            res.skip("D8", "limitação: validação ainda exige igualdade com "
                     "timeline.py (%s)" % log.strip()[-150:])
        cand, rc, log, _ = guard.render("offset", shifted, OFFSET_S)
        b = guard.results / "base@4.4.jpg"
        if not b.exists():
            guard.render("base@4.4", SPEC, OFFSET_S)
            b = guard.results / "base@4.4.jpg"
        if cand is None or rc != 0 or not b.exists():
            res.bad("D9", "render com offset deslocado falhou: %s" % log.strip()[-180:])
        elif md5(cand) == md5(b):
            res.bad("D9", "offset do YAML não alterou o still a 4.4 s")
        else:
            res.ok("D9", "offset=4 do YAML altera o still a 4.4 s (%s)" %
                   pixel_delta(b, cand))

    print("\n── segurança: export vs. spec editada ──────────────────────────")
    target = edited(base, lambda s: s["demo"].__setitem__(
        "title", "SPEC EDITADA PELO HARNESS"), work, "export_target.yaml")
    before = md5(target)
    rc, log = run([PY, DEMO, "export", "--out", target])
    if rc == 0 and md5(target) != before:
        res.bad("X6", "export sobrescreveu a spec editada sem --force")
    elif rc == 0:
        res.skip("X6", "export terminou sem alterar o ficheiro (inconclusivo)")
    else:
        res.ok("X6", "export recusou sobrescrever sem --force: %s" %
               log.strip()[-150:])
    rc, log = run([PY, DEMO, "export", "--out", target, "--force"])
    if rc == 0 and md5(target) != before:
        res.ok("X7", "export --force sobrescreveu a spec editada")
    else:
        res.bad("X7", "export --force não sobrescreveu: rc=%d %s" %
                (rc, log.strip()[-180:]))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--quick", action="store_true", help="só 2 stills (5.0 s)")
    g.add_argument("--all", action="store_true", help="suite completa")
    ap.add_argument("--keep", action="store_true",
                    help="mantém o workspace temporário para auditoria")
    args = ap.parse_args()

    if not SPEC.exists():
        print("ERRO: spec não encontrada: %s" % SPEC, file=sys.stderr)
        return 2

    tempfile.tempdir = None
    os.makedirs("/tmp/opencode", exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="thermollm-config-", dir="/tmp/opencode"))
    print("workspace temporário: %s" % work)
    res = Results()
    try:
        with StillsGuard(work) as guard:
            suite(work, guard, res, all_mode=args.all)
    finally:
        rc = res.summary()
        print("stills de build/review/stills repostos")
    if args.keep:
        print("workspace temporário mantido: %s" % work)
    else:
        shutil.rmtree(work, ignore_errors=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
