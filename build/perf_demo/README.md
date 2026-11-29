# Harness de verificação da configurabilidade total

`check_demo_engine.py` prova, sem vídeos completos e sem síntese de voz, que
cada secção do YAML do demo-engine chega realmente ao output consumido pelo
motor.  É um harness de **configuração**, não de performance — para benchmark
usar `build/perf/`.  Não usa skia.

## Uso

```bash
python3 build/perf_demo/check_demo_engine.py --quick   # 2 stills, smoke test
python3 build/perf_demo/check_demo_engine.py --all     # suite completa
python3 build/perf_demo/check_demo_engine.py --all --keep   # conserva o /tmp
```

Saída: uma linha por verificação com `✓` / `✗` / `·` (SKIP) e contagem final.
O exit code é `1` se houver algum `✗`, `0` caso contrário.

## O que é testado

| ID | Secção | Verificação |
|----|--------|-------------|
| V0/V1 | baseline | `validate --spec` aceita a spec original; `validate --source` passa |
| V2/V3 | baseline | still de `demo.py build --stills` == still de `render.py --spec --stills` (MD5) — só em `--all` |
| V4/V5 | validação | `validate --spec` aceita spec editada; `validate --source` a rejeita |
| Q1 | quick | uma única spec combinada (shots+design+assets) altera o still a 5,0 s |
| C1/C1b | shots | `label.name` de S01 muda o still a 5,0 s; `trans` de S01 → `wipe` muda o still a 3,4 s |
| C2/C2b/C2c | design | `palette.accent`+`sizes.recap`+`fonts.display` a 5,0 s; `sizes.recap` isolado em S36 (250,0 s); `fonts.display` isolado |
| S3/S4 | script | `voice_neural.py --spec` e `audio.py --spec` expõem a fala L01 editada, sem chamar `main()` (logo sem síntese) |
| C4/C4b | assets | trocar `shots[S01].asset` de `cmb` para `deepfield`, e trocar `assets.cmb.render`, muda o still; se o pixel não mudar, cai-se para a verificação de que o loader resolve o novo caminho |
| D5/D7 | demo | `demo.py build --stills` referencia o `silent_output` temporário no log e não grava vídeo |
| D6 | demo | `output` só é usado no mux final; com `--stills` é reportado como SKIP (esperado) |
| D8/D9 | demo | alteração **controlada** de `offset` (3→4) com todos os planos e falas deslocados +1 s: a renderização reage; a validação estrutural ainda não aceita o deslocamento (limitação documentada abaixo) |
| X6/X7 | segurança | `export --out <spec editada>` falha sem `--force` e não altera o ficheiro; com `--force` sobrescreve |
| F1 | YAML estático | indentação de 2 espaços consistente (níveis contíguos 0, 2, 4, …), sem tabs na indentação |
| F2 | YAML estático | nenhuma linha com mais de 140 caracteres; as que excedem são listadas por número de linha |
| F3 | YAML estático | no máximo 700 linhas (meta do compactador: ~500–600) |
| F4 | YAML estático | nenhum asset com `render` redundante (igual a `file`) |
| F5 | YAML estático | `yaml.safe_load` devolve 44 planos, 40 falas, 46 assets e as secções `demo`, `design`, `audio`, `assets`, `defaults`, `script`, `shots` |
| F6 | YAML estático | `demo.py export --out <temporário> --force` produz texto idêntico ao YAML actual (emissor compacto estável) |
| G1 | tokens | todas as chaves numéricas existentes em `design.typography` e/ou `design.layout` são alteradas num spec temporário e pelo menos um still deve mudar; SKIP explícito se as secções ainda não existirem |

## Interfaces assumidas (acordadas com os outros executores)

```
python3 build/demo.py validate --spec <yaml>
python3 build/demo.py validate --source --spec <yaml>
python3 build/demo.py build --spec <yaml> --stills <t> --no-voice --no-audio --jobs 1
python3 build/render.py --spec <yaml> --stills <t> --no-audio --timing build/audio/timing_neural.json
python3 build/voice_neural.py --spec <yaml>
python3 build/audio.py --spec <yaml>
```

O harness não invoca `voice_neural.py` nem `audio.py` com `--spec` directamente:
faz `--help` (para provar que a flag existe) e importa o módulo num subprocesso
para ler as linhas (`rows_from_spec` / `load_rows` / `parse_guide` /
`A.rows_from_spec(args.spec)`).  Assim nenhuma voz é sintetizada e nenhum ficheiro
de áudio é reescrito.

## Contrato dos nomes de tokens

`design_keys.json` é o contrato dos nomes de tokens: é ele que fixa a grafia
das chaves de `design` (incluindo `typography` e `layout`) usadas pelo motor e
pelos executores.  O harness não lê esse ficheiro nem assume nomes de chaves:
G1 descobre as folhas numéricas presentes em `design.typography` e
`design.layout` directamente no YAML e altera todas elas por igual.  Assim,
quando as secções forem adicionadas, o caso passa a exercer qualquer token novo
sem exigir alteração aqui; enquanto não existirem, G1 reporta SKIP com a razão.

Os casos F1–F6 são estáticos (leitura do YAML mais um `export` para o
temporário) e correm tanto em `--quick` como em `--all`.  G1 precisa de render,
por isso só corre em `--all`; em `--quick` é reportado como SKIP.

## Segurança dos artefactos existentes

* `tempfile.mkdtemp(prefix="thermollm-config-", dir="/tmp/opencode")` guarda
  todas as specs editadas, logs e stills de resultado.  A pasta é removida no
  fim (use `--keep` para a conservar).
* `build/review/stills/` é copiado integralmente para o temporário no início e
  **reposto no fim**, mesmo se uma verificação levantar excepção.
  Por isso o harness não deve ser executado em paralelo com outro processo que
  escreva nessa pasta.
* Não são alterados `demo.py`, `render.py`, `voice_neural.py`, `audio.py`,
  YAML, docs, assets, MP4s nem nenhum ficheiro fora de `build/perf_demo/`.

## Limitações conhecidas

1. **`duration`/`offset`:** a validação estrutural exige que o primeiro plano
   comece em 0 e que a spec seja igual a `timeline.py`.  Deslocar todos os
   planos +1 s mantém a contiguidade dos 44 planos, mas viola esses invariantes;
   por isso D8 é reportado como SKIP/limitação em vez de forçar uma edição que
   quebraria a spec.  O efeito no render (D9) é verificado na mesma.
2. **`output` final:** com `--stills` não há mux, logo não há como provar o
   path de entrega sem gravar vídeo.  D6 é SKIP por desenho.
3. **Stills:** o renderizador escreve numa pasta fixa; a comparação é por MD5
   dos JPEGs gerados, com estatística de diferença de pixels apenas para
   diagnóstico.  O grão é determinístico, pelo que MD5s iguais significam
   realmente o mesmo frame.
4. **Fontes:** `fonts.display` é testado com `EBGaramond.ttf`, que existe em
   `build/fonts/`; uma spec que aponte para um ficheiro inexistente deve falhar
   no renderizador (comportamento de erro, não de configurabilidade).

## Estado observado na primeira execução (29/11/2026)

Registo factual, não previsão:

* `--quick`: **10 ✓ / 1 ✗ / 6 SKIP** (exactly 2 stills).
* `--all`: **19 ✓ / 1 ✗ / 2 SKIP**.

A única falha em ambos foi **D5**: o `demo.py build --stills` ainda não imprime
o `silent_output` editado, apesar de o passar ao renderizador (o still é gerado
normalmente e o caminho aparece na linha de comando interna, mas não no stdout).
Os 2 SKIPs de `--all` são as limitações D6 e D8 acima.  A integridade da pasta
`build/review/stills` foi confirmada por MD5 de todos os ficheiros antes e
depois das duas execuções (checksums idênticos).

Depois da integração completa dos outros executores, espera-se que **D5** passe
assim que `cmd_build` imprimir o caminho silencioso em modo `--stills`; todos os
demais casos já passam no estado observado.

Numa execução posterior reportada pelo dono do processo, o resultado foi
**20 ✓ / 0 ✗ / 2 SKIP**.  Esses números são históricos e não incluem F1–F6 nem
G1, que foram acrescentados em seguida: estes só devem ser avaliados com
`--all` depois de integrado o YAML compacto.  Nenhum resultado novo é registado
aqui sem uma execução real do harness.

## Checador estático de limpeza (`check_repo_clean.py`)

`check_repo_clean.py` é rápido e **sem renders**: não lê vídeos, não sintetiza
voz e não escreve ficheiros.  Verifica quatro factos esperados depois da
limpeza v6.2:

| ID | Verificação |
|----|-------------|
| CLEAN | nenhum dos 7 artefactos removidos reapareceu no disco: `build/video_archive/`, `assets/raw/_previous_v2/`, `assets/derived/_previous_v2/`, `assets/raw/_rejected/`, `build/config.yaml`, `build/make_audio.py`, `build/verify.py` |
| YAML | todos os `file`/`render` da secção `assets` de `demo/seta-do-tempo.yaml` existem em disco (mesma resolução de `build/demo.py`: `assets/`, `assets/raw/`, `assets/derived/`) |
| ATTR | todas as linhas de `assets/ATTRIBUTION.csv` (coluna `ficheiro`) têm o ficheiro correspondente em disco |
| PYREF | nenhum `.py` tracked em `build/` contém `config.yaml`, `make_audio.py` ou `verify.py` |

Uso:

```bash
python3 build/perf_demo/check_repo_clean.py
python3 build/perf_demo/check_repo_clean.py --root /caminho/para/outro/checkout
```

A saída é uma linha por verificação com `✓` / `✗` seguida de
`Resumo: N ✓ / N ✗`; o exit code é `1` se houver qualquer `✗`, `0` caso
contrário.  Um erro de leitura (YAML ausente, PyYAML em falta, CSV sem a
coluna `ficheiro`) conta como `✗`, nunca como sucesso inferido.

PYREF exclui o próprio checador e `check_demo_engine.py`, que são os sítios
onde os nomes removidos precisam de ser escritos para serem procurados;
menções em documentação (`.md`) não são consideradas.  A lista de `.py` vem de
`git ls-files -z`, com fallback a `glob` se o git não estiver disponível;
ficheiros tracked mas já ausentes do disco são ignorados.

**Estado da verificação:** o checador foi criado enquanto a limpeza ainda
estava em curso; apenas `python3 -m py_compile` e `--help` foram executados.
O resultado completo não é aqui relatado — deve ser obtido com uma execução
real no final do processo, pelo dono do processo.
