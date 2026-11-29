# Referência rápida do schema — `demo/seta-do-tempo.yaml`

**Princípio:** o YAML descreve **conteúdo e intenção**; o motor calcula layout,
tempos, transições e legendas. `build/demo.py` valida a spec, aplica os
defaults e produz a estrutura `SHOTS` consumida por `build/render.py`.
`build/render.py --spec ...` aplica `design` antes de compor qualquer quadro.
Sem `--spec`, o renderizador continua a ler `build/timeline.py` (fallback).

Comandos e visão geral: [`DEMO.md`](DEMO.md) (não repetidos aqui). Comando
típico de edição: `python3 build/demo.py validate --spec demo/seta-do-tempo.yaml`
e `python3 build/demo.py build --spec demo/seta-do-tempo.yaml`.

Convenções usadas nas tabelas:

- **omissão** = valor usado pelo código quando a chave não está no YAML. Quando
  se diz «—», a chave não tem default no código e deve ser escrita (o valor
  entre parênteses é o do ficheiro actual).
- Tempos em segundos; posições/tamanhos em pixéis numa grelha de 1920×1080.
- `assets` são referenciados por **id**, nunca por nome de ficheiro.
- «não consumido» significa que a chave existe no YAML mas nenhum código a lê;
  é metadado/contrato legível, sem efeito no vídeo.

---

## `demo` — entrega, tempos e encode

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `title` | string | — (`A Seta do Tempo — notas sobre o limite das máquinas`) | Metadado do projecto; **não é renderizado** (o cartão usa `shots[].title`). |
| `slug` | string | — (`seta-do-tempo`) | Metadado; não é usado pelo código. |
| `output` | caminho | — (`deliver/inercia/termollm_1080p25.mp4`) | Destino final do mux em `cmd_build`; a pasta é criada automaticamente. Só usado no mux (com `--stills` não há mux). |
| `silent_output` | caminho | — (`build/animatic_v06_silent.mp4`) | Ficheiro de vídeo sem áudio passado ao `render.py`/`render_parallel.py`; também com `--stills`. |
| `duration` | float > 0 | — (298.0) | Duração declarada; `validate` exige que `shots[-1].end == duration`; `render.py` usa-a como `TOTAL` para o número de frames. |
| `offset` | float ≥ 0 | — (3.0) | Deslocamento aplicado a todas as falas/legendas: tempo absoluto = `script[].start + offset`. Também desloca os tempos lidos do ficheiro de timing. |
| `video.width` | inteiro > 0 | — (1920) | **Só validado**; o renderizador desenha sempre a 1920 px (constante `W`). |
| `video.height` | inteiro > 0 | — (1080) | **Só validado**; o renderizador desenha sempre a 1080 px (constante `H`). |
| `video.fps` | inteiro > 0 | — (25) | `validate` verifica apenas que é positivo; `render_parallel.py` usa-o para dividir frames; `render.py` usa sempre `FPS = 25`. Mudar `fps` sem mudar o código pode tornar a duração do ficheiro inconsistente. |
| `video.crf` | inteiro | — (25) | Passado ao ffmpeg por `cmd_build` (`--crf`). Sem validação de intervalo. |
| `video.preset` | string | — (`veryfast`) | Passado ao ffmpeg por `cmd_build` (`--preset`). |

---

## `design` — identidade visual

`apply_design(spec)` repõe primeiro as constantes do módulo e depois aplica só
as chaves presentes. Valores inválidos (cor ou inteiro) falham no renderizador
com mensagem explícita; `validate` **não** valida `design`.

### `design.palette`

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `paper` | cor `#RRGGBB` | `#F4F1EA` | Fundo de papel, grão, vinheta e véu de fecho. |
| `ink` | cor | `#171717` | Texto sobre papel e sombras. |
| `gray` | cor | `#6C6860` | Texto secundário, notas, rodapé, curva e partículas. |
| `accent` | cor | `#D04A2B` | Filetes, losangos, seta, barras, curva e realces. |
| `ivory` | cor | `#FAF7F0` | Texto e legendas sobre imagem. |
| `duo_black` | cor | `#1A1816` | Tom escuro do duotone aplicado a imagens. |
| `duo_white` | cor | `#F6F2EA` | Tom claro do duotone aplicado a imagens. |
| `duo_mid` | cor | `#867E74` | Tom intermédio do duotone; opcional e ausente do YAML actual. |

As três chaves `duo_*` são opcionais: se omitidas, mantêm-se os valores acima.
O parâmetro `cool` de algumas funções é apenas compatibilidade; não altera o resultado.

### `design.fonts`

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `display` | caminho para `.ttf` | `SpaceGrotesk.ttf` | Títulos, nomes de etiquetas, cartões `recap`/`closing`, fórmula. |
| `sans` | caminho | `Inter.ttf` | Corpo de texto, notas, rodapé, legendas faladas normais. |
| `sans_italic` | caminho | `Inter-Italic.ttf` | Legendas `spec`, traduções, citações, perguntas, afirmações. |

Caminhos relativos são procurados na raiz do projecto e em `build/fonts/`.
Apenas estas três chaves são aceites (`serif`/`italic` são aliases internos do
código, não chaves de config). Ficheiro inexistente → erro no renderizador.

### `design.safe` e `design.sizes`

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `safe.sub_base` | inteiro | 1000 | Linha de base inferior da legenda falada; a imagem da legenda é colada em `sub_base - altura`. |
| `safe.sub_clear` | inteiro | 14 | Folga mínima entre legenda e elementos gráficos (`safe_bottom`). |
| `safe.foot_y` | inteiro | 1042 | Posição y do crédito/rodapé renderizado. |
| `safe.margin_x` | inteiro | 108 | Margem esquerda de rodapés e etiquetas. |
| `sizes.name` | inteiro | 31 | Nome na `label` (reduz automaticamente até 24 para caber). |
| `sizes.note` | inteiro | 21 | Nota na `label`. |
| `sizes.spoken_subtitle` | inteiro | 34 | Legenda falada. |
| `sizes.footer` | inteiro | 13 | Crédito no rodapé (excepto `question`, que usa 16). |
| `sizes.recap` | inteiro | 52 | Linhas do cartão `recap`. |

Os tamanhos de `title`, `question`, `statement`, `closing`, citações e títulos
dentro de `full` **não** são configuráveis por `design.sizes`: são controlados
por `design.typography` (ver abaixo), com o campo por plano `title_size` a
sobrescrever apenas o título do cartão `title`.

### `design.typography` / `design.layout`

Estes dois grupos não aparecem ainda em `demo/seta-do-tempo.yaml`. Servem para
afinar, respectivamente, a escala tipográfica dos cartões/esquemas e as âncoras
de composição (posições de chapas, etiquetas e cartões, larguras máximas de
texto). `apply_design` aceita-os como mapas de inteiros (`typography` > 0,
`layout` ≥ 0), rejeita chaves desconhecidas e repõe o default quando a chave
falta. As tabelas abaixo vêm de `build/perf_demo/design_keys.json`, que cruza
os valores com os locais de uso em `render.py`.

#### `design.typography`

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `full_title` | inteiro > 0 | 58 | Título sobre imagem full-bleed (sans_italic); usado em `Renderer.compose / plano full`. |
| `question` | inteiro > 0 | 74 | Pergunta em itálico leve; usado em `Renderer.question_card / plano question`. |
| `statement` | inteiro > 0 | 64 | Afirmação central em itálico leve; usado em `Renderer.statement_card / plano statement`. |
| `closing` | inteiro > 0 | 84 | Frase de encerramento em display Medium; usado em `Renderer.closing_card / plano closing`. |
| `closing_sub` | inteiro > 0 | 30 | Subtítulo do encerramento, em sans; usado em `Renderer.closing_card / plano closing`. |
| `caption` | inteiro > 0 | 18 | Legenda curta sob chapas; valor por omissão de `caption_layer`; usado em `diptych`/`macro`. |
| `year` | inteiro > 0 | 160 | Número principal do contador de ano (display Medium); usado em `Renderer.compose / plano clock`. |
| `year_note` | inteiro > 0 | 20 | Nota por baixo do contador de ano; usado em `Renderer.compose / plano clock`. |
| `formula` | inteiro > 0 | 56 | Fórmula principal do bloco tipográfico (display Medium); usado em `formula_block / plano boltzmann`. |
| `formula_note` | inteiro > 0 | 15 | Nota/tradução por baixo da fórmula; usado em `formula_block / plano boltzmann`. |
| `arrow_label` | inteiro > 0 | 38 | Rótulo «o sentido do tempo» na seta temporal; usado em `draw_arrow / plano arrow`. |
| `quote` | inteiro > 0 | 38 | Texto da citação em itálico; usado em `Renderer.compose / plano quote`. |
| `title` | inteiro > 0 | 112 | Tamanho por omissão do título quando o plano não define `title_size`; usado em `Renderer.title_card / plano title`. |
| `title_sub` | inteiro > 0 | 30 | Subtítulo do cartão de título; usado em `Renderer.title_card / plano title`. |
| `title_kicker` | inteiro > 0 | 14 | Kicker em maiúsculas com tracking; usado em `Renderer.title_card / plano title`. |
| `title_second` | inteiro > 0 | 56 | Pergunta secundária do cartão de título (campo `second`). |
| `recap_index` | inteiro > 0 | 15 | Numeração 01/02/03 do recap; usado em `Renderer.recap_card / plano recap`. |
| `bars_label` | inteiro > 0 | 18 | Etiquetas QUENTE / FRIO / TRABALHO; usado em `draw_bars / plano bars`. |
| `curve_label` | inteiro > 0 | 22 | Etiquetas V e P dos eixos da curva; usado em `draw_curve / plano curve`. |
| `particle_note` | inteiro > 0 | 30 | Nota «a mistura não se desfaz» nas partículas; usado em `draw_particles / plano particles`. |
| `fac_translation` | inteiro > 0 | 23 | Tradução própria do fac-símile; usado em `boltzmann` e `dossier`. |
| `question_foot` | inteiro > 0 | 16 | Crédito/rodapé do cartão de pergunta; usado em `Renderer.question_card / plano question`. |

#### `design.layout`

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `title_y` | inteiro ≥ 0 | 700 | Centro vertical do título full-bleed (`ty = title_y - altura/2`); usado em `full`. |
| `title_left_x` | inteiro ≥ 0 | 150 | x do título com `title_align: left`; usado em `full`. |
| `label_min_y` | inteiro ≥ 0 | 120 | y mínimo da etiqueta do plano `full`. |
| `label_x` | inteiro ≥ 0 | 150 | Coluna esquerda comum das etiquetas de `medallion`/`boltzmann`/`dossier`. |
| `question_x` | inteiro ≥ 0 | 140 | x do texto da pergunta; usado em `question`. |
| `question_y` | inteiro ≥ 0 | 340 | y do texto da pergunta; usado em `question`. |
| `statement_y` | inteiro ≥ 0 | 400 | y do texto da afirmação central; usado em `statement`. |
| `closing_y` | inteiro ≥ 0 | 350 | y da frase de encerramento; usado em `closing`. |
| `closing_sub_max_y` | inteiro ≥ 0 | 820 | Limite inferior do subtítulo de encerramento; usado em `closing`. |
| `recap_x` | inteiro ≥ 0 | 220 | x das três linhas do recap. |
| `recap_y` | inteiro ≥ 0 | 300 | y da primeira linha do recap. |
| `recap_index_x` | inteiro ≥ 0 | 140 | x da numeração 01/02/03 do recap. |
| `recap_step` | inteiro ≥ 0 | 170 | Espaçamento vertical entre linhas do recap. |
| `plate_right_x` | inteiro ≥ 0 | 1080 | x da chapa na composição `plate-right`. |
| `plate_right_label_x` | inteiro ≥ 0 | 130 | x da etiqueta na composição `plate-right`. |
| `plate_left_x` | inteiro ≥ 0 | 220 | x da chapa na composição `plate-left`. |
| `plate_center_y_offset` | inteiro ≥ 0 | 130 | Deslocamento vertical da chapa centrada. |
| `clock_plate_x` | inteiro ≥ 0 | 150 | x da chapa no plano `clock`. |
| `clock_label_x` | inteiro ≥ 0 | 1130 | x da etiqueta e do contador de ano em `clock`. |
| `clock_label_y` | inteiro ≥ 0 | 625 | y da etiqueta do plano `clock`. |
| `clock_year_y` | inteiro ≥ 0 | 300 | y do contador de ano (a nota fica abaixo dele). |
| `diptych_x` | inteiro ≥ 0 | 130 | x da chapa esquerda e da sua legenda no `diptych`. |
| `collage_inset_x` | inteiro ≥ 0 | 160 | x do `inset`, `inset2` e etiqueta no `collage`. |
| `medallion_x` | inteiro ≥ 0 | 1060 | x da imagem no `medallion`. |
| `medallion_y` | inteiro ≥ 0 | 240 | y da imagem no `medallion`. |
| `dossier_plate_x` | inteiro ≥ 0 | 1230 | x do retrato no `dossier`. |
| `dossier_plate_y` | inteiro ≥ 0 | 130 | y do retrato no `dossier`. |
| `boltzmann_plate_x` | inteiro ≥ 0 | 1100 | x da chapa no `boltzmann`. |
| `boltzmann_plate_y` | inteiro ≥ 0 | 100 | y da chapa no `boltzmann`. |
| `title_card_x` | inteiro ≥ 0 | 120 | x comum do título, kicker e subtítulo no cartão `title`. |
| `title_card_y` | inteiro ≥ 0 | 360 | y do título sem campo `second`. |
| `title_card_second_y` | inteiro ≥ 0 | 340 | y do título com campo `second`. |
| `arrow_x0` | inteiro ≥ 0 | 300 | x inicial da linha da seta temporal. |
| `arrow_y` | inteiro ≥ 0 | 610 | y da linha da seta temporal. |
| `arrow_label_y` | inteiro ≥ 0 | 720 | y do rótulo da seta temporal. |
| `full_title_width` | inteiro ≥ 0 | 1500 | Largura máxima de quebra do título full-bleed. |
| `question_width` | inteiro ≥ 0 | 1450 | Largura máxima da pergunta. |
| `statement_width` | inteiro ≥ 0 | 1450 | Largura máxima da afirmação central. |
| `closing_width` | inteiro ≥ 0 | 1500 | Largura máxima da frase de encerramento. |
| `quote_width` | inteiro ≥ 0 | 1450 | Largura máxima do texto da citação. |
| `caption_width` | inteiro ≥ 0 | 1400 | Largura máxima de quebra de `caption_layer` (`diptych`/`macro`). |
| `title_width` | inteiro ≥ 0 | 1600 | Largura máxima do título do cartão `title`. |
| `year_width` | inteiro ≥ 0 | 700 | Largura máxima do contador de ano em `clock`. |

---

## `audio` — voz, tempos e mistura

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `engine` | string | — (`edge-tts`) | **Metadado: não lido.** `voice_neural.py` usa sempre edge-tts. |
| `voice` | string | `pt-PT-DuarteNeural` | Voz passada ao edge-tts por `voice_neural.py` (`spec_audio_settings`). Sem chave, usa a constante do código. |
| `rates` | lista de strings | `['+0%','-4%','-8%','-12%','-16%','-20%']` | Taxas tentadas por ordem até a fala caber no respectivo slot; se nenhuma couber, usa a última. Lista vazia/inválida → erro. |
| `reserve` | string | — (`espeak-ng pt (-s 128 -p 44 -g 1)`) | **Metadado: não é analisado.** A reserva rule-based em `audio.py` tem `-v pt -s 128 -p 44 -g 1` fixos no código. |
| `timing` | caminho | — (`build/audio/timing_neural.json`) | Tempos reais das falas. `validate` lê-o para conferir o fim das falas, `resolve` gera os tempos absolutos e `cmd_build` passa-o a `render.py` como `--timing` (legendas e sincronia). |
| `reserve_timing` | caminho | — (`build/audio/timing.json`) | **Metadado: não lido.** `timing.json` é escrito por `audio.py` e lido como referência por `voice_neural.py`, mas o caminho vem das constantes do código, não desta chave. |
| `ambient` | caminho | — (`build/audio/ambient.wav`) | **Metadado: não lido.** `audio.py`/`voice_neural.py` geram sempre `build/audio/ambient.wav`. |
| `target_lufs` | número | — (-16) | **Metadado: não lido.** `normalize()` usa `loudnorm=I=-16:TP=-1.5:LRA=11` fixo. |
| `true_peak_dbtp` | número | — (-1.5) | **Metadado: não lido.** Mesma linha de comando fixa acima. |

`cmd_build` chama `voice_neural.py --force` e `audio.py --force`, ou seja,
re-sintetiza a voz em cada build completo. `--no-voice`/`--no-audio` evitam
esse passo (útil ao editar só imagem).

---

## `assets` — registo de imagens

Cada entrada tem o formato:

```yaml
identificador_unico:
  file: nome_ou_caminho_real
  render: nome_usado_pelo_renderizador   # opcional
  license: texto_da_licenca
  credit: texto_do_credito
```

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `file` | string/caminho | obrigatório | Nome real do ficheiro; registado para validação de existência. |
| `render` | string/caminho | igual a `file` | Valor que o loader substitui nos campos `asset`, `fac`, `ghost` e nos `asset` aninhados. Serve para apontar a outra cópia/derivação sem alterar os planos. |
| `license` | string | — | Metadado de proveniência; **não é renderizado**. |
| `credit` | string | — | Metadado de autoria; **não é renderizado**. O crédito visível vem de `shots[].foot`. |

O loader converte ids → nomes (`asset_maps`), pelo que `asset: cmb` resolve para
`assets.cmb.render` (ou `file` se `render` ausente). Um valor não registado é
deixado como está e `validate` rejeita-o. Caminhos com prefixo `derived/` ou
`raw/` são lidos a partir de `assets/`; sem prefixo, o renderizador procura
`assets/raw/` e depois `assets/derived/`. `validate` aceita ficheiros em
`assets/`, `assets/raw/` e `assets/derived/`.

---

## `defaults` — herança por `kind`

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `trans` | string | `dissolve` | Transição de entrada por omissão. |
| `trans_dur` | float em (0, 2] | 0.65 | Duração da transição de entrada. |
| `sub` | `dark`, `light` ou `none` | `dark` | Estilo da legenda falada; `none` desactiva-a no plano. |
| `kinds.<kind>` | mapa | `{}` | Sobrescreve os globais apenas para aquele `kind`. Actualmente: `title/question/recap/statement/closing/arrow → sub: none`; `question → spec: true`; `clock → layout: plate-left, plate_h: 820`; `dossier → plate_h: 540`; `quote → foot: trad. própria`. |

`effective_defaults` = globais (sem `kinds`) actualizados pelo mapa do `kind`;
depois aplica-se `shot.setdefault(...)`, pelo que **um campo de plano só precisa
de ser escrito quando difere do default**. Defaults desconhecidos são
simplesmente ignorados pelo renderizador.

---

## `script` — falas do guião

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `id` | string `LNN` | obrigatório | Identificador único; usado para ligar fala ↔ timing ↔ `line_id`. `audio.rows_from_spec` rejeita formatos diferentes de `L\d\d`. |
| `start` | float ≥ 0 | obrigatório | Entrada da fala **antes do OFFSET**: o áudio coloca-a em `start + offset`. `validate` exige que esse instante caia num único plano. |
| `text` | string não vazio | obrigatório | Texto narrado e legenda falada (salvo `no_sub`). |
| `spec` | bool | ausente (= falso) | Intenção de «interpretação/especulação». **Atenção:** com `--spec`, o renderizador decide o itálico/losango pela constante `timeline.SPEC_LINES`, não por esta flag; o YAML é usado por `export` e `validate`. |
| `no_sub` | bool | ausente (= falso) | Intenção de suprimir a legenda por já existir texto no ecrã. **Atenção:** o renderizador usa a constante `timeline.NO_SUB`, não esta flag. |

---

## `shots` — planos

### Campos comuns e campos usados pelo renderizador

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `id` | string | obrigatório | Identificador do plano; único e usado no lockfile/caches. |
| `start`, `end` | float | obrigatórios | Intervalo do plano; contíguo com os vizinhos. `local = t - start`. |
| `kind` | string | obrigatório | Selecciona a composição. `validate` **não** verifica a lista; um `kind` desconhecido produz fundo de papel vazio. Novos `kind` exigem código em `render.py`. |
| `trans` | string | `dissolve` | Transição de entrada: `cut`, `dissolve`, `paper`, `wipe`, `scale`, `blur` (os únicos aceites por `validate`). Aplicada a partir do último quadro do plano anterior. |
| `trans_dur` | float | 0.65 | Duração da transição; `validate` exige `0 < trans_dur <= 2`. |
| `sub` | `dark`, `light`, `none` | `dark` | Estilo da legenda falada neste plano. |
| `asset` | id de `assets` | depende do `kind` | Imagem de fundo/chapa/fac-símile. Obrigatório nos `kind` visuais. |
| `crop` | lista `[x0,y0,x1,y1]` | sem crop | Recorte em fracções 0–1 da imagem; convertido em tuplo pelo loader. |
| `label` | mapa `{name, note?, spec?}` | sem etiqueta | Nome/nota; só estas três chaves são permitidas, `name` não vazio e `note` com < 120 caracteres. `spec: true` põe a nota em itálico com losango. |
| `foot` | string | vazio | Crédito no rodapé; em `quote` é juntado a `caption` com ` · `. |
| `motion` | mapa `{z0,z1,fx0,fy0,fx1,fy1}` | sem movimento | Zoom e ponto de foco inicial/final; obrigatório em `full` (acesso directo `shot["motion"]`). |
| `layout` | string | depende do `kind` | `plate-right`, `plate-left` ou `center` em `plate`; qualquer outro valor cai em `center`. Em `clock` o valor é ignorado. |
| `spec` | bool | falso (excepto defaults) | Losango/realce em `full` e `title`; itálico da legenda falada é decidido por `timeline.SPEC_LINES`. |
| `line_id` | id de `script` | ausente | Liga o cartão à fala: a sua entrada define o surgimento do texto em `recap`, `question`, `statement` e `closing`. |
| `inset`, `inset2` | mapas `{asset, crop?, height?, caption?}` | ausentes | Imagens sobrepostas em `collage`; `height` por omissão 360 e 110; `caption` **não é renderizado**. |
| `fac`, `fac_caption`, `fac_translation` | id + strings | ausentes | `fac`: fac-símile em `dossier`/`boltzmann`; `fac_translation`: tradução renderizada; `fac_caption`: **metadado, não renderizado**. |
| `highlight` | lista `[x0,y0,x1,y1]` | ausente | Em `quote`, escurece o exterior do rectângulo com transição suave. |
| `text` | string | obrigatório em `question`/`statement`/`closing` | Texto do cartão; em `recap` é ignorado (as três linhas são fixas no código). |
| `title`, `subtitle` | string | ausentes | `title`: cartão `title` e sobreposição em `full`; `subtitle`: cartão `title` e `closing`. |
| `formula` | string | obrigatório em `boltzmann` | Fórmula desenhada; `formula_note` é a nota por baixo. |
| `left`, `right` | mapas `{asset, crop?, caption}` | obrigatórios em `diptych` | Cada lado com imagem e legenda próprias. |

Campos adicionais presentes no YAML ou aceites pelo código:

| chave | tipo | omissão | efeito |
|---|---|---|---|
| `plate_h` | inteiro | 780 (`plate`), 820 (`clock`), 540 (`dossier`) | Altura-alvo da chapa, limitada pela faixa segura. Em `medallion` a chave equivalente é `medallion_h` (560). |
| `label_light` | bool | falso | Etiqueta clara com sombra (`full`). |
| `darken`, `blur` | float | 0 | Escurecimento e desfoque da imagem em `full`. |
| `title_align` | `left`/`center` | `center` | Alinhamento do título sobreposto em `full`. |
| `title_size` | inteiro | 112 | Tamanho do título em `title`. |
| `second` | string | ausente | Segunda linha de `title`, surgida ~3 s depois. |
| `kicker` | string | ausente | Sobre-título em maiúsculas em `title`. |
| `ghost` | id de `assets` | ausente | Imagem fantasma a 10 % de opacidade em `title`. |
| `caption` | string | ausente | Renderizado em `diptych`, `macro` e juntado em `quote`; **ignorado** em `collage`, `arrow` e `particles` (texto fixo no código). |
| `quote` | string | obrigatório em `quote` | Texto da citação. |
| `plate_y` | inteiro | 90 | Posição y da imagem em `quote`. |
| `line` | inteiro 1–3 | obrigatório em `recap` | Qual das três linhas fixas realça. |
| `fac_crop` | lista | sem crop | Recorte específico do fac-símile; aceite pelo código, ausente do YAML actual. |
| `medallion_h` | inteiro | 560 | Altura em `medallion`; ausente do YAML actual. |
| `cool` | bool | falso | Passado ao duotone por compatibilidade; **sem efeito visual**. |
| `pan` | lista | ausente | Presente em S06 mas **não lido** pelo compositor (o movimento das chapas é um seno fixo). |

### Os 18 `kind` do ficheiro e o que cada um usa

| `kind` | campos que afectam o vídeo | nota |
|---|---|---|
| `title` | `title`, `title_size` (112), `subtitle`, `kicker`, `second`, `ghost`, `spec`, `trans`/`trans_dur` | Cartão de papel; `foot`, `label` e `title_align` ignorados. |
| `full` | `asset`, `motion`, `crop`, `darken`, `blur`, `title`, `title_align`, `label`, `label_light`, `foot`, `sub`, `spec` | Imagem a toda a página com vinheta; `motion` obrigatório. |
| `plate` | `asset`, `crop`, `layout`, `plate_h`, `label`, `foot` | Chapa com sombra; `pan` ignorado. |
| `clock` | `asset`, `crop`, `plate_h`, `label`, `foot` | Contador de anos fixo («13,8» → «1789»); `layout` ignorado. |
| `diptych` | `left`, `right` (`asset`, `crop`, `caption`), `foot` | Duas chapas lado a lado; sem `asset`/`label` ao nível do plano. |
| `collage` | `asset`, `crop`, `inset`, `inset2`, `label`, `foot` | `caption` dos insets não aparece. |
| `medallion` | `asset`, `crop`, `label`, `foot`, `medallion_h` | Retrato recortado com traço de acento. |
| `quote` | `asset`, `crop`, `highlight`, `plate_y`, `quote`, `caption`, `foot` | Largura inferida do nome do asset (`carnot`→1500, `clausius`→1600, outro→1400). |
| `bars` | `foot` | Esquema programático QUENTE/FRIO → TRABALHO. |
| `curve` | `foot` | Curva P–V programática; `spec` não é usado. |
| `particles` | `foot` | Mistura programática; `caption` ignorado (texto fixo «a mistura não se desfaz»). |
| `arrow` | `foot` | Seta programática; `caption` ignorado (texto fixo «o sentido do tempo»). |
| `boltzmann` | `asset`, `crop`, `label`, `fac`, `fac_crop`, `fac_translation`, `formula`, `formula_note`, `foot` | `fac_caption` ignorado. |
| `dossier` | `asset`, `crop`, `plate_h`, `label`, `fac`, `fac_crop`, `fac_translation`, `foot` | Retrato à direita + fac-símile à esquerda; `fac_caption` ignorado. |
| `recap` | `line`, `line_id`, `sub: none` | Três frases fixas no código; `sizes.recap` controla o tamanho. |
| `question` | `text`, `line_id`, `foot` (tamanho 16), `sub: none` | `spec: true` dos defaults não altera o cartão. |
| `statement` | `text`, `line_id`, `sub: none` | `foot` não é renderizado neste cartão. |
| `closing` | `text`, `subtitle`, `line_id`, `sub: none` | Fim com véu de papel nos últimos 1,4 s. |

Nota: `render.py` também implementa `macro` (`asset`, `crop`, `caption`, `foot`),
mas esse `kind` não aparece na spec actual — por isso não conta na lista dos 18.

---

## Regras e validação

`python3 build/demo.py validate --spec CAMINHO` verifica a própria spec, sem
exigir igualdade com `timeline.py`:

- Pelo menos um plano; `id` de plano únicos; `end > start`.
- Planos contíguos: `shots[i].end == shots[i+1].start`.
- Primeiro plano começa em `0.0`; último termina exactamente em `demo.duration`.
- `duration > 0`, `offset >= 0`, `video.width/height/fps` positivos.
- `trans` dentro de `{cut, dissolve, paper, wipe, scale, blur}` e
  `0 < trans_dur <= 2`.
- Todo o `asset`/`fac`/`ghost` (incluindo os aninhados em `left`, `right`,
  `inset`, `inset2`) está registado em `assets` e o ficheiro existe.
- `label` só com `name`, `note`, `spec`; `name` não vazio; `note` com < 120 caracteres.
- Pelo menos uma fala; ids únicos (o formato `LNN` é exigido por
  `audio.rows_from_spec`); texto não vazio; cada `script[].start + offset`
  cai num único plano; se o timing existir, o fim da fala não ultrapassa
  `demo.duration`.
- Os ids marcados em `timeline.SPEC_LINES`/`timeline.NO_SUB` existem no `script`;
  as flags do YAML podem ser editadas livremente (ver armadilhas).

`validate --source` acrescenta `deep_diff(timeline.SHOTS, shots_from_spec(YAML))`:
falha no primeiro campo diferente. É a prova de reprodutibilidade em relação ao
filme entregue; **não** é exigida por `build`.

`export` regenera o YAML a partir de `timeline.py` + `GUIAO.md` e verifica o
round-trip antes de escrever. Se o destino existir e diferir do texto gerado,
recusa sobrescrever sem `--force` (ver armadilhas). `resolve` escreve
`build/demo.resolved.json` com defaults, tempos absolutos das falas e planos.
`build` começa por `validate`, depois gera voz, áudio, vídeo silencioso e mux.

---

## Receitas rápidas

Todas partem de `demo/seta-do-tempo.yaml`; validar com
`python3 build/demo.py validate --spec demo/seta-do-tempo.yaml`.

**1. Mudar a cor de acento**

```yaml
design:
  palette:
    accent: '#2E6F4E'
```

Altera filetes, losangos, seta, barras e curva. Não é preciso repetir as outras
cores: cada chave ausente mantém o valor por omissão.

**2. Trocar a fonte dos títulos**

```yaml
design:
  fonts:
    display: EBGaramond.ttf
```

Afeta `title`, `recap`, `closing` e nomes de etiquetas. O ficheiro tem de existir
em `build/fonts/` ou na raiz; o renderizador falha com erro explícito se não
existir.

**3. Alterar uma fala e gerar voz nova**

```yaml
script:
- id: L01
  start: 1.0
  text: Havia o tempo antes das máquinas de vapor.
```

Depois: `python3 build/demo.py build --spec demo/seta-do-tempo.yaml`. O `build`
já passa `--force` ao `voice_neural.py` e ao `audio.py`, regravando
`timing_neural.json` com a nova duração. Se a fala deixar de caber no slot,
a ferramenta prova as taxas de `audio.rates` pela ordem.

**4. Trocar a imagem de um plano**

```yaml
shots:
- id: S01
  start: 3.0
  end: 7.0
  kind: full
  asset: deepfield        # era cmb; id tem de estar em assets:
  foot: NASA / ESA · domínio público   # actualiza também o crédito visível
```

Para usar outra cópia do mesmo ficheiro sem tocar nos planos, altera-se
`assets.cmb.render` em vez do `asset` do plano.

**5. Mudar crédito/rodapé**

```yaml
shots:
- id: S01
  foot: NASA / WMAP Science Team · domínio público · adapt.
```

O texto de `assets.cmb.credit` é metadado e não aparece no vídeo; o que aparece
é sempre `foot`.

**6. Alterar `offset`/duração com planos contíguos**

Passar o cartão inicial de 3 para 4 s e manter as falas no mesmo instante
absoluto (4,0 s):

```yaml
demo:
  duration: 299.0
  offset: 4.0
script:
- id: L01
  start: 0.0        # era 1.0; 0.0 + 4.0 = 4.0 s absolutos
shots:
- id: S00
  start: 0.0        # o primeiro plano TEM de continuar em 0
  end: 4.0          # era 3.0
- id: S01
  start: 4.0        # era 3.0
  end: 8.0          # era 7.0
# ...todos os planos seguintes deslocados +1 s; o último passa a terminar em 299.0
```

Não desloques `S00` para 1.0: `validate` exige começo em 0. Ajusta a duração ao
novo fim do último plano. `validate --source` falhará, como esperado, porque a
spec deixou de ser igual a `timeline.py`.

**7. Mudar a pasta de saída**

```yaml
demo:
  output: deliver/novo/termollm_1080p25.mp4
  silent_output: build/novo/animatic_silent.mp4
```

As pastas são criadas automaticamente por `cmd_build`. Com `--stills`, só
`silent_output` é usado; `output` entra apenas no mux final.

**8. Adicionar um plano com um `kind` existente**

Inserir um `full` de 1 s entre S01 e S02 (o resto dos planos tem de ser
deslocado +1 s e `duration` passa a 299.0):

```yaml
- id: S01b
  start: 7.0
  end: 8.0
  kind: full
  asset: earth
  motion: {z0: 1.1, z1: 1.0, fx0: 0.5, fy0: 0.5, fx1: 0.5, fy1: 0.5}
  label: {name: Terra, note: Apollo 17, 1972}
  foot: NASA / Apollo 17 · domínio público
- id: S02
  start: 8.0        # era 7.0
  end: 11.5         # era 10.5 → ajustar também os seguintes (+1 s)
```

Usa apenas `kind` já implementado em `render.py`; um `kind` novo não é criado
por YAML.

---

## Armadilhas

- **`export` sem `--force` não sobrescreve.** O código compara o ficheiro
  existente com o YAML gerado a partir de `timeline.py` e, se diferir, aborta
  com erro e não escreve nada (confirmado em `cmd_export`). `--force` é que
  autoriza a substituição. `build`/`validate`/`resolve` nunca chamam `export`.
- **Caches do render.** `apply_design` corre no arranque com `--spec` e limpa
  os caches do processo (fontes, sombras, textos, duotonizações, ghost e fundo
  de papel); por isso uma alteração de `design` no YAML aparece logo num novo
  processo. Dentro do mesmo processo os resultados são cacheados por
  `lru_cache` e não são recalculados. `--stills` escreve sempre em
  `build/review/stills/tXXXX.X.jpg` (o mesmo instante sobrescreve o JPEG
  anterior). A voz rule-based usa WAVs em `build/audio/lines/` e só é
  re-sintetizada se `--force`/settings mudarem; o `build` do demo já passa
  `--force` aos dois scripts de áudio.
- **`check_congruence.py` valida o filme entregue, não uma spec arbitrária.**
  Não aceita `--spec`: importa `timeline.py`, exige 44 planos/40 falas, lê
  `script/GUIAO.md`, `build/audio/timing.json` e `assets/ATTRIBUTION.csv`.
  Depois de editar o YAML, usa `demo.py validate`/`validate --source` e, se
  quiseres actualizar essas verificações, actualiza também as fontes fixas.
- **Reserva espeak-ng / edge-tts.** `audio.reserve` é apenas descritivo: a
  reserva em `audio.py` exige o binário `espeak-ng` e a voz neural exige o
  pacote `edge-tts`. Declarar a reserva no YAML não dispensa nenhum dos dois
  quando o respectivo comando corre.
- **`script.start` e o timing de referência.** `voice_neural.generate_rows`
  sobrepõe `start`/`duration` com os valores de `build/audio/timing.json`
  (o timing rule-based antigo). Se mudares apenas `script[].start`, a primeira
  passagem de `build` ainda usa os tempos antigos para a voz neural e para as
  legendas; é preciso correr `audio.py --spec ...` antes de
  `voice_neural.py --spec ... --force` (ou repetir o `build`) para propagar
  os novos tempos.
- **`script.spec` / `script.no_sub` não comandam o renderizador** quando se usa
  `--spec`: as legendas em itálico/com losango e as supressões vêm das
  constantes `SPEC_LINES`/`NO_SUB` de `timeline.py`.
- **Campos puramente declarativos:** `demo.title`, `demo.slug`, `audio.engine`,
  `audio.reserve`, `audio.reserve_timing`, `audio.ambient`, `audio.target_lufs`,
  `audio.true_peak_dbtp`, `assets.*.license`, `assets.*.credit`, `shot.pan`,
  `shot.fac_caption` e os `caption` de `arrow`/`particles` não alteram o vídeo.
  `demo.video.width`/`height` também não alteram os pixels.
