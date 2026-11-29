#!/usr/bin/env python3
"""Checador estático de limpeza do repositório — «A Seta do Tempo».

Sem renders, sem síntese de voz, sem escrita de ficheiros. Verifica quatro
factos que devem ser verdadeiros depois da limpeza v6.2:

    CLEAN  os arquivos/ scripts removidos não voltaram a aparecer no disco;
    YAML   todos os `file` e `render` da secção `assets` do YAML existem;
    ATTR   todas as linhas de `assets/ATTRIBUTION.csv` existem em disco;
    PYREF  nenhum `.py` tracked em `build/` referencia `config.yaml`,
           `make_audio.py` ou `verify.py`.

O próprio checador e o harness `check_demo_engine.py` são excluídos de PYREF:
são exactamente os sítios onde esses nomes têm de ser escritos para os
procurar. Menções em documentação (`.md`) também não contam.

Uso:
    python3 build/perf_demo/check_repo_clean.py [--root CAMINHO]

Saída: uma linha por verificação com ✓ / ✗ e contagem final.  O exit code é
1 se houver algum ✗, 0 caso contrário.  Falhas de leitura (YAML ausente,
PyYAML em falta, etc.) são reportadas como ✗ — nunca inferidas como sucesso.
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # reportado como falha em YAML, não como erro de importação
    yaml = None

ROOT_DEFAULT = Path(__file__).resolve().parents[2]
SPEC_REL = "demo/seta-do-tempo.yaml"
ATTR_REL = "assets/ATTRIBUTION.csv"

# Artefactos que a limpeza v6.2 removeu e que não devem reaparecer.
REMOVED = (
    "build/video_archive",
    "assets/raw/_previous_v2",
    "assets/derived/_previous_v2",
    "assets/raw/_rejected",
    "build/config.yaml",
    "build/make_audio.py",
    "build/verify.py",
)

# Nomes obsoletos proibidos em .py tracked de build/.
STALE = ("config.yaml", "make_audio.py", "verify.py")
STALE_RE = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in STALE) + r")\b")

# Verificação/harness: menções legais porque são o código que procura os nomes.
HARNESS = frozenset({
    "build/perf_demo/check_repo_clean.py",
    "build/perf_demo/check_demo_engine.py",
})

MAX_DETAILS = 12


class Results:
    """Conta ✓/✗ e imprime cada verificação numa linha."""

    def __init__(self):
        self.passed = 0
        self.failed = 0

    def ok(self, cid, msg):
        self.passed += 1
        print("  ✓ %-5s %s" % (cid, msg), flush=True)

    def bad(self, cid, msg):
        self.failed += 1
        print("  ✗ %-5s %s" % (cid, msg), flush=True)

    def summary(self):
        print("\nResumo: %d ✓  /  %d ✗" % (self.passed, self.failed), flush=True)
        return 1 if self.failed else 0


def shortened(items):
    return ", ".join(items[:MAX_DETAILS]) + (
        " … (+%d)" % (len(items) - MAX_DETAILS)
        if len(items) > MAX_DETAILS else "")


def asset_exists(root, name):
    """Mesma resolução de build/demo.py: assets/, assets/raw/, assets/derived/."""
    name = str(name)
    path = Path(name)
    if path.is_absolute() or ".." in path.parts:
        return False
    return any((root / base / name).exists()
               for base in ("assets", "assets/raw", "assets/derived"))


def unsafe_name(name):
    path = Path(str(name))
    return path.is_absolute() or ".." in path.parts


def check_removed(res, root):
    """CLEAN: nenhum artefacto da limpeza v6.2 voltou a aparecer."""
    present = [p for p in REMOVED if (root / p).exists()]
    if present:
        res.bad("CLEAN", "%d artefactos removidos reapareceram: %s" %
                (len(present), shortened(present)))
    else:
        res.ok("CLEAN", "nenhum dos %d artefactos da limpeza v6.2 reapareceu" %
               len(REMOVED))


def check_yaml_assets(res, root):
    """YAML: todos os `file`/`render` registados apontam para ficheiros reais."""
    spec_path = root / SPEC_REL
    if not spec_path.is_file():
        res.bad("YAML", "spec não encontrada: %s" % SPEC_REL)
        return
    if yaml is None:
        res.bad("YAML", "PyYAML não disponível; não é possível ler %s" % SPEC_REL)
        return
    try:
        spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    except Exception as exc:
        res.bad("YAML", "falha ao ler %s: %r" % (SPEC_REL, exc))
        return
    assets = spec.get("assets") if isinstance(spec, dict) else None
    if not isinstance(assets, dict):
        res.bad("YAML", "secção assets ausente ou não é mapeamento")
        return

    problems, refs = [], 0
    for ident, meta in assets.items():
        if not isinstance(meta, dict):
            problems.append("%s: registo não é mapeamento" % ident)
            continue
        for key in ("file", "render"):
            if meta.get(key) in (None, ""):
                continue
            name = meta[key]
            refs += 1
            if unsafe_name(name):
                problems.append("%s.%s=%s (fora de assets/)" % (ident, key, name))
            elif not asset_exists(root, name):
                problems.append("%s.%s=%s" % (ident, key, name))
    if problems:
        res.bad("YAML", "%d referências inválidas: %s" %
                (len(problems), shortened(problems)))
    else:
        res.ok("YAML", "%d assets, %d referências file/render; todas existem" %
               (len(assets), refs))


def check_attribution(res, root):
    """ATTR: cada linha de ATTRIBUTION.csv aponta para um ficheiro real."""
    path = root / ATTR_REL
    if not path.is_file():
        res.bad("ATTR", "ficheiro não encontrado: %s" % ATTR_REL)
        return
    try:
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            fields = reader.fieldnames
            rows = list(reader)
    except Exception as exc:
        res.bad("ATTR", "falha ao ler %s: %r" % (ATTR_REL, exc))
        return
    if not fields or "ficheiro" not in fields:
        res.bad("ATTR", "coluna `ficheiro` ausente em %s" % ATTR_REL)
        return

    problems, checked = [], 0
    for no, row in enumerate(rows, 2):  # L1 é o cabeçalho
        name = (row.get("ficheiro") or "").strip()
        if not name:
            continue
        checked += 1
        if unsafe_name(name):
            problems.append("L%d: %s (fora de assets/)" % (no, name))
        elif not asset_exists(root, name):
            problems.append("L%d: %s" % (no, name))
    if problems:
        res.bad("ATTR", "%d entradas sem ficheiro: %s" %
                (len(problems), shortened(problems)))
    else:
        res.ok("ATTR", "%d linhas com ficheiro; todas existem em disco" % checked)


def tracked_python(root):
    """Lista .py tracked em build/; usa glob se o git não estiver disponível."""
    try:
        proc = subprocess.run(["git", "ls-files", "-z"], cwd=str(root),
                              capture_output=True, text=True, timeout=30,
                              check=False)
        if proc.returncode == 0 and proc.stdout:
            files = [f for f in proc.stdout.split("\0")
                     if f.startswith("build/") and f.endswith(".py")]
            return sorted(files), "git ls-files"
    except (OSError, subprocess.SubprocessError):
        pass
    files = [str(p.relative_to(root)) for p in (root / "build").rglob("*.py")]
    return sorted(files), "glob (git indisponível)"


def check_py_references(res, root):
    """PYREF: nenhum .py tracked em build/ refere os nomes removidos."""
    files, source = tracked_python(root)
    if not files:
        res.bad("PYREF", "nenhum .py encontrado em build/ (%s)" % source)
        return
    hits, scanned, skipped = [], 0, 0
    for rel in files:
        if rel in HARNESS:
            continue
        path = root / rel
        if not path.is_file():  # tracked mas removido pelo working tree
            skipped += 1
            continue
        scanned += 1
        text = path.read_text(encoding="utf-8", errors="replace")
        for no, line in enumerate(text.splitlines(), 1):
            if STALE_RE.search(line):
                hits.append("%s:L%d: %s" % (rel, no, line.strip()[:70]))
    if hits:
        res.bad("PYREF", "%d referências obsoletas: %s" %
                (len(hits), shortened(hits)))
    else:
        extra = "; %d tracked ausentes do disco ignorados" % skipped if skipped else ""
        res.ok("PYREF", "%d .py scaneados (%s); nenhuma referência obsoleta%s" %
               (scanned, source, extra))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT_DEFAULT,
                    help="raiz do repositório (por omissão: detectada a partir "
                         "da localização deste ficheiro)")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    if not root.is_dir():
        print("ERRO: raiz não é directório: %s" % root, file=sys.stderr)
        return 2

    print("Raiz: %s" % root)
    res = Results()
    check_removed(res, root)
    check_yaml_assets(res, root)
    check_attribution(res, root)
    check_py_references(res, root)
    return res.summary()


if __name__ == "__main__":
    sys.exit(main())
