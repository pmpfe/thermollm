# Demo-engine — spec YAML

O demo-engine separa **conteúdo/intenção** de _layout/tempos calculados_. O
ficheiro `demo/seta-do-tempo.yaml` é legível por pessoas e descreve o filme;
`build/demo.py` valida-o, aplica defaults, resolve tempos e produz a mesma
estrutura `SHOTS` que `build/render.py` já consome. O motor — não o YAML —
calcula composição, transições, legendas e colocação de áudio.

**O YAML é a fonte de verdade para `build`:** os comandos `build`, `validate`
e `resolve` aceitam `--spec CAMINHO`; `build` passa esse `--spec` a
`voice_neural.py`, `audio.py`, `render.py`/`render_parallel.py`. A voz sai de
`audio.voice` no YAML (não é preciso `--voice`). Editar o YAML já não exige
alterar `timeline.py` nem passar por `export`.

## Comandos

```bash
python3 build/demo.py export     # timeline.py + GUIAO.md -> YAML (round-trip)
python3 build/demo.py export --out demo/copia.yaml
python3 build/demo.py export --out demo/seta-do-tempo.yaml --force
python3 build/demo.py validate                     # validação estrutural
python3 build/demo.py validate --spec demo/copia.yaml
python3 build/demo.py validate --source           # + comparação exacta com timeline.SHOTS
python3 build/demo.py resolve                      # build/demo.resolved.json (lockfile)
python3 build/demo.py build --spec demo/copia.yaml # voz + áudio + render + mux
python3 build/demo.py build --stills 3.0,63.0,253.0
python3 build/demo.py build --jobs 4 --hw          # render paralelo + mux
python3 build/render_parallel.py --jobs 4 --spec demo/seta-do-tempo.yaml \
    --timing build/audio/timing_neural.json \
    --out build/animatic_v06b_silent.mp4 --hw --crf 25
python3 build/render.py --spec demo/seta-do-tempo.yaml --stills 63.0 \
    --timing build/audio/timing_neural.json
```

Sem `--spec`, `render.py` continua a importar `timeline.py` (fallback). Com
`--spec`, o YAML passa a ser a fonte de verdade; o conteúdo entregue é
idêntico ao do fallback (mesmo fotograma, mesmo MD5, testado em 63,0 s).

`export` **recusa sobrescrever** um ficheiro existente que difira do YAML
gerado a partir de `timeline.py`, para não apagar edições do utilizador:
use `--out` para outro destino ou `--force` para confirmar a substituição.
O round-trip interno (`shots_from_spec(YAML) == timeline.SHOTS`) continua a
ser verificado antes de qualquer escrita.

## Esquema

| Secção | Conteúdo |
|---|---|
| `demo` | título, slug, ficheiro de entrega, `duration`, `offset`, vídeo (`width`, `height`, `fps`, `crf`, `preset`) |
| `design` | paleta (`paper #F4F1EA`, `ink #171717`, `gray #6C6860`, `accent #D04A2B`, `ivory #FAF7F0`), fontes, margens seguras, `sizes`, `typography` e `layout` (ver `DEMO_REFERENCE.md`) |
| `audio` | motor/voz (`pt-PT-DuarteNeural`), taxas, ficheiros de timing, reserva espeak-ng, alvo LUFS/true peak |
| `assets` | registo por id: `file` (caminho real), `render` (nome usado pelo renderizador), `license`, `credit` |
| `defaults` | `trans`, `trans_dur`, `sub` e `kinds` (ex.: `dossier.plate_h: 540`, `title.sub: none`) |
| `script` | falas: `id`, `start` (s, relativo ao cartão), `text`, `spec`, `no_sub` (estes dois só quando `true`) |
| `shots` | planos com `id`, `start`, `end`, `kind` e só os campos que diferem dos defaults |

A spec actual tem 44 planos e 40 falas, mas estes números são apenas o
conteúdo entregue: `validate` aceita qualquer spec estruturalmente válida
(com pelo menos um plano e uma fala).

Os planos referenciam assets por id (`asset: cmb`), não por nome de ficheiro.
Crops e `highlight` são listas no YAML e voltam a tuplos no loader; `motion`
é um mapa com `z0/z1/fx0/fy0/fx1/fy1`. `label` tem apenas `name`, `note` e,
quando aplicável, `spec`.

### Exemplo mínimo

```yaml
demo:
  title: A Seta do Tempo
  duration: 298.0
  offset: 3.0
  video: {width: 1920, height: 1080, fps: 25, crf: 25, preset: veryfast}
  output: deliver/inercia/termollm_1080p25.mp4
  silent_output: build/animatic_v06_silent.mp4
defaults:
  trans: dissolve
  trans_dur: 0.65
  sub: dark
assets:
  cmb: {file: cmb.jpg, render: cmb.jpg, license: domínio público, credit: NASA / WMAP}
  clock: {file: clock.jpg, render: clock.jpg, license: domínio público, credit: Musée du Louvre}
shots:
  - {id: S00, start: 0.0, end: 3.0, kind: title, trans: cut, sub: none,
     title: A SETA DO TEMPO, subtitle: notas sobre o limite das máquinas}
  - id: S01
    start: 3.0
    end: 7.0
    kind: full
    asset: cmb
    label: {name: Radiação cósmica de fundo, note: ~13,8 mil milhões de anos}
```

## O que o `validate` verifica

Validação **estrutural** da própria spec — não exige igualdade com
`timeline.SHOTS`:

- Pelo menos um plano; IDs de plano únicos; cada plano com `end > start`;
  planos contíguos (fim de um == início do seguinte); o primeiro começa em 0
  e o último termina em `demo.duration`.
- `demo.duration > 0`, `demo.offset >= 0` e `width`, `height`, `fps` positivos
  (os valores da spec, não 298/3/1920×1080@25 fixos).
- Transições em `{cut, dissolve, paper, wipe, scale, blur}` e `trans_dur`
  em `(0, 2]`.
- Todo o asset referenciado existe no registo `assets:` e o ficheiro existe
  em `assets/`, `assets/raw/` ou `assets/derived/`.
- Labels só com `name`/`note`/`spec`, com nome não vazio e nota curta.
- Pelo menos uma fala, IDs de fala únicos, texto não vazio e cada entrada
  (com `demo.offset`) cai num único plano; se o ficheiro de timing existir,
  o fim de cada fala não passa de `demo.duration`.
- Os IDs marcados em `timeline.SPEC_LINES`/`timeline.NO_SUB` existem no
  `script`: as listas do guião **não** são impostas como conjuntos fixos de
  falas `spec`/`no_sub` (esses flags podem ser editados livremente).

`validate --source` acrescenta a verificação exacta que era obrigatória
antes desta alteração: `deep_diff(timeline.SHOTS, shots_from_spec(YAML))`.
Falha com o caminho do primeiro campo diferente. É a opção explícita para
provar a reprodutibilidade do filme entregue a partir de `timeline.py`.

## Fase 1 — render paralelo

`build/render_parallel.py` divide os 7450 frames em N intervalos **inteiros**
(`i*7450//N … (i+1)*7450//N`), sem gaps nem overlaps, e lança N workers
`render.py --start-frame/--frames`. Cada worker calcula as transições de
entrada com a linha temporal completa. Os chunks são concatenados com
`ffmpeg -f concat -c copy`; se perder frames, há fallback com re-encode pelo
filtro `concat`. `--jobs 1` mantém o comportamento sequencial.

Benchmark de 30 s nesta máquina (VAAPI, CRF 25):

| jobs | tempo | taxa |
|---:|---:|---:|
| 1 | 49,0 s | 15,3 fps |
| 4 | 23,5 s | 31,9 fps |

Filme completo com 4 jobs: **236,1 s (31,6 fps)**, 7450 frames, 298,0 s —
abaixo do objectivo de 8 min. Antes da cache de duotonizações o mesmo filme
levou 847,5 s; a Fase 1 inclui `duotone_cached`/`duotone_width` para não
reprocessar fac-símiles grandes em cada quadro (sem alterar o aspecto visual).

## Limitações / próxima fase

- O YAML descreve conteúdo; não há ainda um registo de `kind` independente
  do Python (novos `kind` exigem código em `render.py`).
- Os tokens de design são lidos pelo renderizador: `palette`, `fonts`, `safe`,
  `sizes`, `typography` e `layout` alteram o resultado. Ainda assim, alguns
  afastamentos internos e tamanhos pouco reutilizados continuam como literais
  no `render.py`; a lista completa das chaves e defaults está em
  `build/perf_demo/design_keys.json` e a referência em `DEMO_REFERENCE.md`.
- O concat por `-c copy` preserva todos os frames, mas cada chunk tem GOP
  independente: os pixels descodificados podem diferir ligeiramente do
  render sequencial (diferença média < 1,3/255 nos fotogramas comparados).
- Sem Skia/MoviePy/Remotion: PIL/NumPy + ffmpeg continuam a ser o motor.
- Próximas fases possíveis: kind registry declarativo, expor os últimos
  afastamentos internos como tokens, aceleração híbrida com Skia (ver
  `build/perf/PERF_PLAN.md`) e `--jobs` integrado no `render.py` em vez do
  wrapper.
