# Prompt — «geminifl»: nova demo só por YAML

**Versão:** 1.0 · 2026-12-01
**Repositório (público):** <https://github.com/pmpfe/thermollm>
**Ficheiro a produzir:** `demo/geminifl.yaml`

> **Mensagem para colar no chat (com este ficheiro anexado):**
>
> «Anexo `PROMPT_GEMINIFL.md`. Lê o ficheiro inteiro e produz o YAML pedido, respeitando todas as regras. Repositório de referência: https://github.com/pmpfe/thermollm. Responde apenas com o YAML completo num bloco de código e, no fim, um resumo de 5 linhas.»

---

## 1. Missão

Produzir **um único ficheiro YAML completo** (`demo/geminifl.yaml`) que descreva uma
nova demo do mesmo universo temático do filme «A Seta do Tempo», mas com:

- **título novo** (e cartão de abertura novo);
- **narração nova** (texto integralmente reescrito, em português europeu);
- **sequência nova** (outra ordem, outro ritmo, outras imagens em cada momento);
- **estilo gráfico novo** (paleta, fonte de display, escala tipográfica e composição).

O YAML é a **única** fonte de verdade. Não é permitido alterar código, imagens,
fontes ou qualquer outro ficheiro do repositório. O motor já implementa tudo o
que é preciso; o YAML apenas escolhe e ordena.

O resultado será validado e renderizado com:

```bash
python3 build/demo.py validate --spec demo/geminifl.yaml
python3 build/demo.py build    --spec demo/geminifl.yaml
```

---

## 2. O que podes consultar no repositório

Se tiveres acesso à rede, lê primeiro:

| Ficheiro | Para quê |
|---|---|
| `demo/seta-do-tempo.yaml` | Exemplo completo e actual do schema (44 planos, 40 falas). |
| `build/DEMO_REFERENCE.md` | Referência de todas as chaves, defaults e `kind`. |
| `build/fonts/` | As únicas fontes disponíveis. |
| `assets/ATTRIBUTION.csv` | Proveniência dos fac-símiles e retratos. |

Se não conseguires ler o repositório, este documento é **auto-suficiente**: o
bloco `assets:` do Anexo A é para copiar tal e qual, e as secções abaixo
descrevem tudo o que o motor aceita.

---

## 3. Regras invioláveis (sem excepções)

1. **Não inventes assets.** Usa apenas os identificadores do bloco `assets:`
   do Anexo A, copiado **sem alterar** `file`, `render`, `license` ou `credit`.
2. **Não inventes fontes.** Só existem:
   `SpaceGrotesk.ttf`, `Inter.ttf`, `Inter-Italic.ttf`, `EBGaramond.ttf`,
   `EBGaramond-Italic.ttf`, `EBGaramond-SemiBold.ttf`,
   `EBGaramond-SemiBoldItalic.ttf`.
3. **Não inventes `kind`.** Só os 19 implementados (secção 7).
4. **Duração fixa:** `demo.duration: 298.0` e `demo.offset: 3.0`. Os scripts de
   áudio importam estas constantes do código; mudá-las parte o alinhamento.
5. **Vídeo fixo:** `width: 1920`, `height: 1080`, `fps: 25`.
6. **Timing fixo:** `audio.timing: build/audio/timing_neural.json`. É o ficheiro
   que o motor escreve e lê; qualquer outro caminho falha.
7. **Saídas `geminifl`:**
   ```yaml
   output: deliver/geminifl/termollm_1080p25.mp4
   silent_output: build/geminifl_silent.mp4
   ```
8. **Sem imagens geradas por IA, sem URLs, sem HTML, sem campos novos** fora
   dos documentados.
9. **Português europeu.** Nada de «você», «a gente», gerúndio à brasileira
   («está fazendo») nem ortografia do Acordo de 1990 em formas divergentes.
   Usa «está a fazer», «século XVIII», «mil milhões».
10. **O ficheiro tem de ser YAML válido** (`yaml.safe_load`), sem âncoras,
    sem tags, sem `...` e sem placeholders por preencher.

---

## 4. Formato da resposta

1. Um único bloco de código ```yaml com o ficheiro **completo**, pronto a gravar
   como `demo/geminifl.yaml`.
2. Depois do bloco, **5 linhas** de resumo: título, duração, número de planos,
   número de falas, paleta (5 cores) e fontes.
3. Nada de comentários longos dentro do YAML; no máximo uma linha `#` por
   secção, se ajudar à leitura.

---

## 5. Estrutura obrigatória do ficheiro

O topo tem exactamente estas sete secções, por esta ordem:

```yaml
demo:      # metadados, duração, caminhos, encode
design:    # paleta, fontes, tamanhos, tipografia, layout
audio:     # voz, taxas, timing
assets:    # registo de imagens (copiar do Anexo A)
defaults:  # herança por kind (copiar da secção 6.5)
script:    # falas LNN
shots:     # planos
```

### 5.1 `demo`

```yaml
demo:
  title: 'Título novo — subtítulo novo'   # metadado; NÃO é renderizado
  slug: geminifl
  output: deliver/geminifl/termollm_1080p25.mp4
  silent_output: build/geminifl_silent.mp4
  duration: 298.0
  offset: 3.0
  video: {width: 1920, height: 1080, fps: 25, crf: 25, preset: veryfast}
```

O título **visível** é o do plano `title` (`shots[].title`), não este.

### 5.2 `design`

Só as chaves presentes são aplicadas; as ausentes mantêm o default do motor.
Para garantir um estilo **diferente**, altera obrigatoriamente:

- pelo menos **3 cores** de `palette`;
- `fonts.display` (por exemplo `EBGaramond.ttf` ou `Inter.ttf`);
- pelo menos **5** valores de `typography`;
- pelo menos **5** valores de `layout`.

#### `design.palette`

| chave | default | efeito |
|---|---|---|
| `paper` | `#F4F1EA` | fundo de papel, grão, vinheta, véu final |
| `ink` | `#171717` | texto sobre papel, sombras |
| `gray` | `#6C6860` | notas, rodapés, curvas, partículas |
| `accent` | `#D04A2B` | filetes, losangos, seta, barras, realces |
| `ivory` | `#FAF7F0` | texto/legendas sobre imagem |
| `duo_black` | `#1A1816` | tom escuro do duotone (opcional) |
| `duo_white` | `#F6F2EA` | tom claro do duotone (opcional) |
| `duo_mid` | `#867E74` | tom intermédio do duotone (opcional) |

Mantém contraste: `paper` claro com `ink` escuro; `ivory` claro para imagens.
Evita accents pastel sobre paper claro.

#### `design.fonts`

| chave | default | uso |
|---|---|---|
| `display` | `SpaceGrotesk.ttf` | títulos, nomes, recap, closing, fórmula |
| `sans` | `Inter.ttf` | corpo, notas, rodapé, legendas |
| `sans_italic` | `Inter-Italic.ttf` | citações, traduções, perguntas, afirmações |

#### `design.safe` e `design.sizes`

Defaults: `sub_base: 1000`, `sub_clear: 14`, `foot_y: 1042`, `margin_x: 108`;
`name: 31`, `note: 21`, `spoken_subtitle: 34`, `footer: 13`, `recap: 52`.
Podes afinar 1–3 destes, mas não é obrigatório.

#### `design.typography` (22 chaves; inteiro > 0)

```
full_title 58 · question 74 · statement 64 · closing 84 · closing_sub 30
caption 18 · year 160 · year_note 20 · formula 56 · formula_note 15
arrow_label 38 · quote 38 · title 112 · title_sub 30 · title_kicker 14
title_second 56 · recap_index 15 · bars_label 18 · curve_label 22
particle_note 30 · fac_translation 23 · question_foot 16
```

#### `design.layout` (43 chaves; inteiro ≥ 0)

```
title_y 700 · title_left_x 150 · label_min_y 120 · label_x 150
question_x 140 · question_y 340 · statement_y 400 · closing_y 350
closing_sub_max_y 820 · recap_x 220 · recap_y 300 · recap_index_x 140
recap_step 170 · plate_right_x 1080 · plate_right_label_x 130
plate_left_x 220 · plate_center_y_offset 130 · clock_plate_x 150
clock_label_x 1130 · clock_label_y 625 · clock_year_y 300 · diptych_x 130
collage_inset_x 160 · medallion_x 1060 · medallion_y 240
dossier_plate_x 1230 · dossier_plate_y 130 · boltzmann_plate_x 1100
boltzmann_plate_y 100 · title_card_x 120 · title_card_y 360
title_card_second_y 340 · arrow_x0 300 · arrow_y 610 · arrow_label_y 720
full_title_width 1500 · question_width 1450 · statement_width 1450
closing_width 1500 · quote_width 1450 · caption_width 1400
title_width 1600 · year_width 700
```

Alterações seguras: ±40–80 px. Não aproximes `title_card_y` de 1000 nem
`closing_y` de 900 (o texto pode sair do ecrã). Em caso de dúvida, omite a chave.

### 5.3 `audio`

```yaml
audio:
  engine: edge-tts
  voice: pt-PT-DuarteNeural
  rates: [+0%, -4%, -8%, -12%, -16%, -20%]
  reserve: espeak-ng pt (-s 128 -p 44 -g 1)
  timing: build/audio/timing_neural.json
  reserve_timing: build/audio/timing.json
  ambient: build/audio/ambient.wav
  target_lufs: -16
  true_peak_dbtp: -1.5
```

`engine`, `reserve`, `reserve_timing`, `ambient`, `target_lufs` e
`true_peak_dbtp` são metadados (não são lidos). `voice`, `rates` e `timing`
**são** lidos. Mantém-nos exactamente assim.

### 5.4 `assets`

Copia o bloco do **Anexo A** sem alterações. Podes não usar todos os assets;
não podes acrescentar nem renomear nenhum.

### 5.5 `defaults`

Copia exactamente:

```yaml
defaults:
  trans: dissolve
  trans_dur: 0.65
  sub: dark
  kinds:
    title: {sub: none}
    question: {sub: none, spec: true}
    recap: {sub: none}
    statement: {sub: none}
    closing: {sub: none}
    arrow: {sub: none}
    clock: {layout: plate-left, plate_h: 820}
    dossier: {plate_h: 540}
    quote: {foot: trad. própria}
```

### 5.6 `script` — falas

Lista ordenada por `start` crescente. Cada item:

```yaml
- {id: L01, start: 1.0, text: 'Frase nova em português europeu.'}
- {id: L02, start: 6.0, spec: true, text: 'Outra frase.'}
- {id: L03, start: 12.0, no_sub: true, text: 'Terceira.'}
```

| campo | regra |
|---|---|
| `id` | `LNN` único, em maiúsculas; nesta demo, `L01`…`L40` |
| `start` | ≥ 0; tempo **antes** do offset; absoluto = `start + 3.0` |
| `text` | não vazio; é narração **e** legenda |
| `spec` | opcional; põe a legenda em itálico com losango |
| `no_sub` | opcional; suprime a legenda quando já há texto no ecrã |

**Ritmo obrigatório:**

- **40 falas, com ids `L01`–`L40`, sem saltos.** O motor exige que existam os
  ids marcados no código (`L09, L10, L11, L13, L16, L23, L27, L28, L33–L40`);
  usar a série completa é a forma segura de cumprir isso.
- 7–12 palavras por fala (ideal: 8–11).
- Distribui os `start` entre 1.0 e 291.0, com passo médio de ~7.4 s
  (40 falas em 290 s).
- Intervalo entre `start` consecutivos: 6–9 s; nunca menos de 5 s.
- Regra prática para não haver sobreposição: `palavras ≤ (intervalo − 1) × 2,2`.
  Por exemplo, um intervalo de 6 s pede no máximo 11 palavras.
- Cada `start + 3.0` tem de cair **dentro de um único plano**.
- A última fala começa antes de 290 s e tem de terminar antes de 298 s.
- Uma fala por plano narrativo; não empilhes duas falas no mesmo plano curto.

### 5.7 `shots` — planos

Lista contígua, por ordem cronológica. Regras estruturais:

- 36–44 planos.
- O primeiro começa em `0.0`; o último termina exactamente em `298.0`.
- `shots[i].end == shots[i+1].start` (sem buracos nem sobreposições).
- `id` único (`S00`, `S01`, …).
- `trans` ∈ `{cut, dissolve, paper, wipe, scale, blur}`; `trans_dur` ∈ (0, 2].
- Um plano pode ter 2–14 s; o cartão inicial `title` deve ter 3 s.

Campos comuns:

| campo | uso |
|---|---|
| `kind` | obrigatório; ver secção 7 |
| `asset` | id de `assets`; obrigatório nos kinds visuais |
| `crop` | `[x0, y0, x1, y1]` em fracções 0–1 |
| `label` | `{name, note?, spec?}`; `note` < 120 caracteres |
| `foot` | crédito visível no rodapé; usa a fonte real do asset |
| `sub` | `dark`, `light` ou `none` |
| `spec` | losango/realce de hipótese |
| `line_id` | liga o cartão à fala que o revela |

---

## 6. Regras de validação (o motor vai verificar)

O comando `validate` falha se:

- faltar um plano, um `id` repetir-se, ou `end <= start`;
- os planos não forem contíguos;
- o primeiro não começar em `0.0` ou o último não terminar em `298.0`;
- `trans` estiver fora do conjunto ou `trans_dur` fora de (0, 2];
- um `asset`/`fac`/`ghost` (incluindo `left`, `right`, `inset`, `inset2`) não
  estiver registado em `assets:` ou o ficheiro não existir;
- `label` tiver campos além de `name`/`note`/`spec`, `name` vazio, ou
  `note` com 120 ou mais caracteres;
- não houver falas, um `id` repetir, o texto estiver vazio, ou
  `start + 3.0` não cair num único plano;
- o fim de uma fala (segundo o timing existente) ultrapassar 298 s.

Além disso, o renderizador falha se:

- `design.palette` tiver cor inválida;
- `design.fonts` apontar para ficheiro inexistente;
- `design.typography`/`layout` tiver chave desconhecida ou valor inválido;
- um plano `full` não tiver `motion` com as seis chaves
  `z0, z1, fx0, fy0, fx1, fy1`;
- um `plate` não tiver `layout` ou `label`;
- um `clock` não tiver `label`;
- um `diptych` não tiver `left` e `right`, cada um com `asset` e `caption`;
- um `collage` não tiver `inset` (com `asset`) ou `label`;
- um `medallion` não tiver `label`;
- um `quote` não tiver `quote`;
- um `macro` não tiver `caption`;
- um `boltzmann` não tiver `formula`, `formula_note` ou `label`;
- um `dossier` não tiver `fac` ou `label`.

---

## 7. Os 19 `kind` disponíveis

| `kind` | obrigatórios | opcionais / notas |
|---|---|---|
| `title` | `title` | `title_size`, `subtitle`, `kicker`, `second`, `ghost`, `spec`; `foot`/`label` ignorados |
| `full` | `asset`, `motion` (6 chaves) | `crop`, `darken`, `blur`, `title`, `title_align`, `label`, `label_light`, `foot`, `sub`, `spec` |
| `plate` | `asset`, `layout`, `label` | `crop`, `plate_h`, `foot`; `layout` ∈ `plate-right`/`plate-left`/`center` |
| `clock` | `asset`, `label` | `crop`, `plate_h`, `foot`; **contador fixo** `13,8` → `1789`; evitar |
| `diptych` | `left`, `right` (cada com `asset` e `caption`) | `crop` por lado, `foot` |
| `collage` | `asset`, `inset` (com `asset`), `label` | `crop`, `inset2`, `foot`; `inset.height` 360/110 |
| `medallion` | `asset`, `label` | `crop`, `foot`, `medallion_h`; imagem em duotone |
| `quote` | `asset`, `quote` | `crop`, `highlight`, `plate_y`, `caption`, `foot` |
| `macro` | `asset`, `caption` | `crop`, `foot`; pormenor em duotone |
| `bars` | — | `foot`; esquema fixo QUENTE/FRIO → TRABALHO |
| `curve` | — | `foot`; curva P–V programática |
| `particles` | — | `foot`; texto fixo «a mistura não se desfaz» |
| `arrow` | — | `foot`; texto fixo «o sentido do tempo» |
| `boltzmann` | `asset`, `label`, `formula`, `formula_note` | `crop`, `fac`, `fac_crop`, `fac_translation`, `foot` |
| `dossier` | `asset`, `label`, `fac` | `crop`, `plate_h`, `fac_crop`, `fac_translation`, `foot` |
| `recap` | `line` (1–3) | **texto fixo no código**; não usar nesta demo |
| `question` | `text` | `line_id`, `foot`; pergunta em itálico |
| `statement` | `text` | `line_id`; afirmação central |
| `closing` | `text` | `subtitle`, `line_id`; encerramento com véu final |

### Textos fixos no código (importante)

Estes `kind` desenham texto que **não** vem do YAML. Usa-os só se o texto fixo
fizer sentido na nova narração:

- `recap` mostra sempre:
  1. «Da máquina a vapor aos limites da matéria.»
  2. «A termodinâmica mostra o que é possível — e o que não é.»
  3. «O mesmo perguntamos à informação e às ideias.»
  → **Não uses `recap`** nesta demo.
- `clock` mostra sempre `13,8` / «mil milhões de anos» e depois `1789` /
  «a revolução». → Evita, salvo se o plano for exactamente sobre isso.
- `arrow`: «o sentido do tempo».
- `particles`: «a mistura não se desfaz».
- `bars`: QUENTE / FRIO / TRABALHO.
- `curve`: eixos V e P.

`boltzmann` aceita fórmula e nota livres (`formula`, `formula_note`), por isso é
seguro.

---

## 8. Briefing criativo

### Tema

O filme original percorre, em 4:58, este arco:

1. O tempo antes das máquinas; autómatos que imitam a vida
   (pato de Vaucanson, Escritor de Jaquet-Droz).
2. La Mettrie («o homem é uma máquina») e Paley (o relojoeiro).
3. A máquina a vapor avança antes da teoria (Watt; Lazare Carnot).
4. Sadi Carnot, 1824: a potência motriz do calor é independente dos agentes;
   o limite de todas as máquinas.
5. Clapeyron: a curva P–V; o calórico estava errado, o resultado não.
6. Joule: equivalente mecânico; Thomson: dissipação; Clausius: entropia (1865).
7. A segunda lei dá uma seta ao tempo; Boltzmann: `S = k log W`, contagem
   estatística dos estados.
8. Para além das máquinas: estrelas, universo, radiação cósmica de fundo.
9. Informação e computação: Landauer (apagar um bit custa energia), Shannon,
   Jaynes, Wheeler, Vopson (hipótese contestada).
10. Fecho: os limites da máquina que pensa; «falta o Carnot da máquina que pensa».

A nova demo **mantém este território** (tempo, calor, trabalho, entropia,
informação, pensamento) mas **muda o ângulo**. Não é um resumo do original:
é outro ensaio, com outra tese e outra ordem.

### Ângulos possíveis (escolhe um ou inventa outro)

- **O preço do pensamento** — do carvão ao data centre: pensar também dissipa.
- **A memória do fogo** — o calor como arquivo; a irreversibilidade da memória.
- **Contar o invisível** — a estatística como forma de ver o tempo.
- **O limite e o atalho** — o que a termodinâmica proíbe e o que a computação
  contorna.

### Título

- Novo, curto, em maiúsculas no cartão (`title: 'O PREÇO DO PENSAMENTO'`).
- Pode ter um `subtitle` de uma linha.
- O `demo.title` pode ser «Título — subtítulo» (metadado).
- Não repitas «A Seta do Tempo».

### Narração

- 40 falas (`L01`–`L40`), 7–12 palavras cada, português europeu.
- Frases concretas, com sujeito e verbo; evita abstracção vazia.
- Usa os factos e as fontes que já existem nos assets (Carnot 1824, Joule 1843,
  Clausius 1865, Boltzmann 1896, Thomson 1852, Landauer 1961, Shannon 1948).
- Marca com `spec: true` as frases que são interpretação/hipótese.
- Marca com `no_sub: true` as falas que repetem texto já visível no ecrã
  (citações em `quote`, cartões `question`/`statement`/`closing`).
- O texto é narrado **literalmente** pelo sintetizador: sem indicações cénicas,
  sem parênteses técnicos, sem asteriscos, sem markdown.
- O fecho deve ser uma frase própria, não a do filme original.

### Sequência

- 36–44 planos, com outra ordem e outro ritmo.
- Alterna respiração: um plano longo de citação (10–16 s), dois ou três planos
  curtos de 4–6 s, um cartão de 6–8 s.
- Usa pelo menos **8 `kind` diferentes** e pelo menos **3 transições diferentes**
  além de `dissolve`.
- Inclui pelo menos **4 fac-símiles** (`quote`, `dossier`, `boltzmann` ou `macro`).
- Inclui pelo menos **2 planos programáticos** (`bars`, `curve`, `particles`,
  `arrow`) para dar textura visual.
- Inclui **1 cartão `title`** de abertura (3 s) e **1 `closing`** final (4–6 s).
- Evita `recap` e `clock` (texto fixo).
- Cada `line_id` de cartão deve apontar para uma fala que comece no início desse
  cartão (ou até 0,5 s depois).

### Estilo gráfico

Constrói uma identidade **claramente diferente** da v6:

- **Paleta:** escolhe uma família coerente. Exemplos:
  - «arquivo frio»: paper `#F2F4F1`, ink `#101418`, gray `#5B6470`,
    accent `#1F5C4A`, ivory `#FBFCF8`;
  - «papel queimado»: paper `#F6EFE3`, ink `#1B1512`, gray `#6B5B4B`,
    accent `#8C2F1B`, ivory `#FFF9EF`;
  - «azul de laboratório»: paper `#F4F6FA`, ink `#0E1420`, gray `#56617A`,
    accent `#2456A6`, ivory `#FBFCFE`.
- **Display:** `EBGaramond.ttf` para um tom de arquivo científico, ou
  `Inter.ttf` para um tom geométrico. Mantém `sans`/`sans_italic` em Inter para
  legibilidade das legendas.
- **Tipografia:** mexe em 5–8 valores (por exemplo `title`, `question`,
  `quote`, `closing`, `caption`, `formula`).
- **Layout:** mexe em 5–8 valores (por exemplo `title_card_x`, `title_card_y`,
  `question_y`, `closing_y`, `plate_right_x`, `recap_step`).
- **Duotone:** podes definir `duo_black`/`duo_white` para dar um tom próprio às
  imagens de `quote`/`medallion`/`macro`. Se mudares `paper` para uma família
  fria, ajusta também `duo_white`/`duo_black` para o duotone não destoar.
- Não uses cores néon, gradientes ou sombras coloridas: o motor desenha chapas
  com sombra suave e grão de papel.

### Créditos

Cada plano com imagem deve ter `foot` com a fonte e a licença, em português e
curto. Usa o `credit` do bloco `assets:` como base. Em `quote`, `caption` é a
referência bibliográfica (obra, ano, página) e `foot` o crédito da imagem.
Nunca inventes uma fonte ou uma página.

---

## 9. Checklist final (verifica antes de responder)

- [ ] O ficheiro abre com `demo:`, `design:`, `audio:`, `assets:`, `defaults:`,
      `script:`, `shots:`.
- [ ] `duration: 298.0`, `offset: 3.0`, `fps: 25`, `1920×1080`.
- [ ] `output` e `silent_output` com `geminifl`.
- [ ] `audio.timing: build/audio/timing_neural.json`.
- [ ] O bloco `assets:` é o do Anexo A, sem alterações.
- [ ] Só usei ids de asset desse bloco.
- [ ] 36–44 planos; primeiro `start: 0.0`; último `end: 298.0`.
- [ ] Todos os `end` coincidem com o `start` seguinte.
- [ ] Todos os `trans` são válidos; todos os `trans_dur` estão em (0, 2].
- [ ] Todos os `full` têm `motion` com 6 chaves.
- [ ] Todos os `plate` têm `layout` e `label`; todos os `dossier` têm `fac`.
- [ ] Todos os `collage` têm `inset`; todos os `macro` têm `caption`.
- [ ] Todos os `diptych` têm `left` e `right` com `asset` e `caption`.
- [ ] Todos os `quote` têm `quote`; todos os `boltzmann` têm `formula`.
- [ ] 40 falas `L01`–`L40` únicas; nenhuma vazia; intervalos de 6–9 s.
- [ ] Cada `start + 3.0` cai num único plano.
- [ ] Cada `line_id` existe no `script`.
- [ ] Nenhum `label.note` tem 120 ou mais caracteres.
- [ ] Não usei `recap` nem `clock`.
- [ ] Mudei pelo menos 3 cores, a fonte de display, 5 `typography` e 5 `layout`.
- [ ] O texto está em português europeu e não repete o título original.
- [ ] O YAML é válido e não tem placeholders.

---

## Anexo A — bloco `assets:` para copiar tal e qual

`license` e `credit` são metadados de proveniência e **não** aparecem no vídeo;
o crédito visível é sempre o `foot` de cada plano. Não alteres `file` nem
`render`: são os caminhos reais dos ficheiros.

```yaml
assets:
  sadi_carnot: {file: sadi_carnot.jpg, license: Public domain, credit: Louis-Léopold Boilly}
  lazare_carnot: {file: lazare_carnot.jpg, license: Public domain, credit: Louis-Léopold Boilly}
  clapeyron: {file: clapeyron.png, license: Domínio público (PD-old), credit: Autor anónimo}
  watt: {file: watt.jpg, license: Public domain, credit: Henry Howard}
  joule2: {file: joule2.jpg, license: Public domain, credit: Unknown author}
  kelvin2: {file: kelvin2.jpg, license: No restrictions, credit: 'Russell & Sons, London.'}
  clausius: {file: clausius.jpg, license: CC0, credit: 'AIP Emilio Segrè Visual Archives, Lande Collection'}
  boltzmann4: {file: boltzmann4.jpg, license: Public domain (PD-US), credit: Autor anónimo}
  sig_sadi: {file: sig_sadi.png, license: Public domain, credit: Sadi Carnot (1796-1832)}
  sig_lazare: {file: sig_lazare.png, license: Public domain, credit: Lazare Nicolas Marguerite Carnot}
  sig_clausius: {file: sig_clausius.png, license: Public domain, credit: Rudolf Clausius}
  sig_boltzmann: {file: sig_boltzmann.png, license: Public domain, credit: Ludwig Boltzmann}
  sig_kelvin: {file: sig_kelvin.png, license: Public domain, credit: 'Connormah, Lord Kelvin'}
  sig_watt: {file: sig_watt.png, license: Public domain, credit: James Watt}
  vaucanson_duck2: {file: vaucanson_duck2.jpg, license: Public domain, credit: 'A. Konby (?)'}
  vaucanson_toys: {file: vaucanson_toys.jpg, license: Public domain, credit: Unknown author}
  jaquetdroz_writer: {file: jaquetdroz_writer.jpg, license: CC BY-SA 4.0, credit: Gre regiment}
  lamettrie: {file: lamettrie.jpg, license: CC0, credit: Rijksmuseum}
  paley: {file: paley.jpg, license: Public domain (PD-Art), credit: George Romney (1734–1802)}
  guillotine: {file: guillotine.jpg, license: CC0, credit: 'Anonyme, graveur'}
  ship: {file: ship.jpg, license: CC0, credit: Rijksmuseum}
  watt_painting: {file: watt_painting.jpg, license: Public domain, credit: James Eckford Lauder (1811-1869)}
  clock: {file: clock.jpg, license: Public domain, credit: Jean-Antoine Houdon / Charles de Wailly}
  cmb: {file: cmb.jpg, license: Public domain, credit: NASA / WMAP Science Team}
  deepfield: {file: deepfield.jpg, license: Public domain, credit: NASA and the European Space Agency}
  solar: {file: solar.jpg, license: Public domain, credit: NASA}
  earth: {file: earth.jpg, license: Public domain, credit: Harrison Schmitt / Apollo 17 (NASA)}
  clausius_quote: {file: clausius_quote.png, license: Public domain, credit: Rudolf Clausius}
  carnot_1824_title: {file: derived/carnot_1824_title.png, render: carnot_1824_title.png, license: Domínio público, credit: Sadi Carnot}
  carnot_1824_p38_quote: {file: derived/carnot_1824_p38_quote.png, render: carnot_1824_p38_quote.png, license: Domínio público, credit: Sadi Carnot}
  lcarnot_1803_title: {file: derived/lcarnot_1803_title.png, render: lcarnot_1803_title.png, license: Domínio público, credit: Lazare Carnot}
  thomson_1852_p304: {file: derived/thomson_1852_p304.png, render: thomson_1852_p304.png, license: Domínio público, credit: William Thomson}
  clapeyron_1837_fig1: {file: derived/clapeyron_1837_fig1.png, render: clapeyron_1837_fig1.png, license: Domínio público, credit: Émile Clapeyron}
  lamettrie_1748_p7_quote: {file: derived/lamettrie_1748_p7_quote.png, license: Domínio público, credit: Julien Offray de La Mettrie}
  paley_1802_p3_watchmaker: {file: derived/paley_1802_p3_watchmaker.png, license: Domínio público, credit: William Paley}
  lcarnot_1803_p255_choc: {file: derived/lcarnot_1803_p255_choc.png, render: lcarnot_1803_p255_choc.png, license: Domínio público, credit: Lazare Carnot}
  boltzmann_1896_p115_wahrscheinlichkeit: {file: derived/boltzmann_1896_p115_wahrscheinlichkeit.png, license: Domínio público, credit: Ludwig Boltzmann}
  joule_1843_p839_equivalent: {file: derived/joule_1843_p839_equivalent.png, license: Domínio público, credit: James Prescott Joule}
  vaucanson_1742_p22_imitation: {file: derived/vaucanson_1742_p22_imitation.png, license: Domínio público, credit: Jacques de Vaucanson}
  lamettrie_1748_p7: {file: raw/_source_primary/lamettrie_1748_p7.png, license: Domínio público, credit: Internet Archive}
  paley_1802_p3: {file: raw/_source_primary/paley_1802_p3.png, license: Domínio público, credit: Internet Archive}
  lcarnot_1803_title_full: {file: raw/_source_primary/lcarnot_1803_title_full.png, license: Domínio público, credit: Internet Archive}
  lcarnot_1803_p255: {file: raw/_source_primary/lcarnot_1803_p255.png, license: Domínio público, credit: Internet Archive}
  boltzmann_1896_p115: {file: raw/_source_primary/boltzmann_1896_p115.png, license: Domínio público, credit: Internet Archive}
  joule_1843_p839: {file: raw/_source_primary/joule_1843_p839.png, license: Domínio público, credit: Internet Archive}
  vaucanson_1742_p22: {file: raw/_source_primary/vaucanson_1742_p22.png, license: Domínio público, credit: Internet Archive}
```

### O que cada asset mostra

| id | conteúdo | usos naturais |
|---|---|---|
| `sadi_carnot` | retrato litografado de Sadi Carnot | `plate`, `medallion` |
| `lazare_carnot` | retrato de Lazare Carnot | `plate`, `collage` |
| `clapeyron` | retrato de Émile Clapeyron | `medallion` |
| `watt` | retrato de James Watt | `plate` |
| `joule2` | retrato de James Prescott Joule | `dossier` |
| `kelvin2` | fotografia de William Thomson, 1906 | `plate` |
| `clausius` | retrato de Rudolf Clausius | `plate` |
| `boltzmann4` | fotografia de Ludwig Boltzmann, 1902 | `boltzmann` |
| `sig_*` | assinaturas recortadas (PNG transparente) | `ghost`, `plate` decorativo |
| `vaucanson_duck2` | o pato digeridor de Vaucanson | `dossier` |
| `vaucanson_toys` | gravura de autómatos de Vaucanson | `plate` |
| `jaquetdroz_writer` | fotografia do Escritor de Jaquet-Droz | `full`, `title` (ghost) |
| `lamettrie` | retrato de La Mettrie | `dossier` |
| `paley` | retrato de William Paley (Romney) | `dossier` |
| `guillotine` | gravura de guilhotina (Paris, 1792) | `diptych` |
| `ship` | gravura de navio (Rijksmuseum) | `diptych` |
| `watt_painting` | Watt a contemplar a máquina a vapor (Lauder) | `full` |
| `clock` | pêndulo Lepaute (Louvre) | `plate` (não `clock`) |
| `cmb` | radiação cósmica de fundo (WMAP) | `full`, `plate` |
| `deepfield` | campo profundo do Hubble | `full` |
| `solar` | imagem do Sol (NASA) | `full` |
| `earth` | «Blue Marble», Apollo 17 | `full` |
| `clausius_quote` | fac-símile da citação de Clausius, 1865 | `quote` |
| `carnot_1824_title` | folha de título das *Réflexions*, 1824 | `plate` |
| `carnot_1824_p38_quote` | fac-símile da p. 38 de Carnot | `quote` |
| `lcarnot_1803_title` | folha de título de Lazare Carnot, 1803 | `collage`, `plate` |
| `thomson_1852_p304` | fac-símile de Thomson, 1852, p. 304 | `quote` |
| `clapeyron_1837_fig1` | figura P–V de Clapeyron, 1837 | `plate`, `macro` |
| `lamettrie_1748_p7_quote` | fac-símile de *L'Homme machine*, p. 7 | `dossier` |
| `paley_1802_p3_watchmaker` | fac-símile do relojoeiro, 1802, p. 3 | `dossier` |
| `lcarnot_1803_p255_choc` | fac-símile sobre o choque, 1803, p. 255 | `collage`, `macro` |
| `boltzmann_1896_p115_wahrscheinlichkeit` | fac-símile de 1896, p. 115 | `boltzmann` |
| `joule_1843_p839_equivalent` | fac-símile do equivalente mecânico, 1843, p. 839 | `dossier` |
| `vaucanson_1742_p22_imitation` | fac-símile de Vaucanson, 1742, p. 22 | `dossier` |
| `*_full`, `*_p115`, `*_p839`, `*_p22` | digitalizações de página inteira | `quote`, `macro`, `plate` |

---

## Anexo B — esqueleto de referência (não copiar literalmente)

O bloco abaixo mostra a forma e a ordem das secções. **Tem comentários e
placeholders** (`# …`, `TÍTULO NOVO`): substitui tudo por conteúdo real e
remove os comentários antes de responder. Para o bloco `assets:`, copia o
Anexo A.

```yaml
demo:
  title: 'TÍTULO NOVO — subtítulo novo'
  slug: geminifl
  output: deliver/geminifl/termollm_1080p25.mp4
  silent_output: build/geminifl_silent.mp4
  duration: 298.0
  offset: 3.0
  video: {width: 1920, height: 1080, fps: 25, crf: 25, preset: veryfast}
design:
  palette: {paper: '#F4F6FA', ink: '#0E1420', gray: '#56617A', accent: '#2456A6', ivory: '#FBFCFE'}
  fonts: {display: EBGaramond.ttf, sans: Inter.ttf, sans_italic: Inter-Italic.ttf}
  typography: {title: 104, question: 78, statement: 66, closing: 88, quote: 40}
  layout: {title_card_x: 140, title_card_y: 340, question_y: 320, closing_y: 330, plate_right_x: 1060}
audio:
  engine: edge-tts
  voice: pt-PT-DuarteNeural
  rates: [+0%, -4%, -8%, -12%, -16%, -20%]
  timing: build/audio/timing_neural.json
assets:
  # copiar o Anexo A
defaults:
  trans: dissolve
  trans_dur: 0.65
  sub: dark
  kinds:
    title: {sub: none}
    question: {sub: none, spec: true}
    recap: {sub: none}
    statement: {sub: none}
    closing: {sub: none}
    arrow: {sub: none}
    clock: {layout: plate-left, plate_h: 820}
    dossier: {plate_h: 540}
    quote: {foot: trad. própria}
script:
- {id: L01, start: 1.0, text: 'Frase de abertura, curta e concreta.'}
# … 40 falas, L01–L40 …
shots:
- {id: S00, start: 0.0, end: 3.0, kind: title, trans: cut, title: 'TÍTULO NOVO', subtitle: 'subtítulo novo'}
- id: S01
  start: 3.0
  end: 9.0
  kind: full
  sub: light
  asset: deepfield
  motion: {z0: 1.0, z1: 1.1, fx0: 0.48, fy0: 0.5, fx1: 0.52, fy1: 0.5}
  label: {name: Campo profundo, note: 'Hubble'}
  label_light: true
  foot: NASA / ESA · domínio público
# … planos contíguos até 298.0 …
- id: S43
  start: 294.0
  end: 298.0
  kind: closing
  trans: paper
  trans_dur: 1.0
  text: 'Frase final própria.'
  line_id: L40
  subtitle: 'Uma linha de remate.'
```

---

## Anexo C — erros que reprovam imediatamente

| Erro | Correcção |
|---|---|
| `duration` diferente de 298.0 | repõe 298.0 |
| planos com buraco ou sobreposição | `end` de um = `start` do seguinte |
| primeiro plano em 3.0 | tem de ser 0.0 |
| último plano em 297.0 | tem de ser 298.0 |
| `asset` não registado | usa só ids do Anexo A |
| `label.note` com 130 caracteres | encurta para < 120 |
| `full` sem `motion` | acrescenta as 6 chaves |
| `plate` sem `layout` ou `label` | acrescenta `layout` e `label` |
| `dossier` sem `fac` ou `label` | acrescenta `fac` e `label` |
| `collage` sem `inset` ou `label` | acrescenta `inset` e `label` |
| `quote` sem `quote` | acrescenta o texto da citação |
| `macro` sem `caption` | acrescenta a legenda |
| `boltzmann` sem `formula_note` | acrescenta `formula` e `formula_note` |
| `line_id` inexistente | usa um `LNN` do `script` |
| fala a começar fora de qualquer plano | move o `start` para dentro do plano |
| duas falas no mesmo plano curto | separa em planos distintos |
| `recap` com texto novo | não uses `recap` |
| `clock` com outro ano | não uses `clock` |
| fonte inexistente | usa só as 7 fontes listadas |
| `trans: fade` | usa `dissolve` |
| `trans_dur: 2.5` | máximo 2 |
| falta `assets:` | copia o Anexo A |
| falta `audio.timing` | usa `build/audio/timing_neural.json` |

---

## Anexo D — notas sobre o motor (para não te surpreenderes)

- O renderizador desenha sempre a 1920×1080; `video.width/height` só são
  validados.
- O `fps` do YAML é usado pelo render paralelo; mantém 25.
- `sub: light` serve para legendas sobre imagens escuras; `sub: dark` sobre
  papel; `sub: none` desliga.
- `label_light: true` torna a etiqueta clara com sombra, para imagens escuras.
- Em `full`, `darken` (0–1) e `blur` (px) ajudam o texto a ler-se.
- Em `quote`, `highlight` é o rectângulo `[x0,y0,x1,y1]` que fica nítido;
  o exterior escurece.
- Em `dossier` e `boltzmann`, `fac_translation` é a tradução própria que
  aparece no ecrã; `fac_caption` é metadado e não aparece.
- Em `collage`, `caption` dos insets não é renderizado; usa `foot` para o
  crédito. Mantém `inset.height` ≤ 380 e `inset2.height` ≤ 160 para a etiqueta
  não sair do ecrã.
- Em `boltzmann`, mantém `formula_note` curta (ex.: «notação de Planck»); é
  desenhada na mesma largura da fórmula.
- No cartão `title`, usa um título de 1–2 linhas; títulos muito longos podem
  ocupar o ecrã todo.
- Em `plate`, `layout: center` centra a chapa; `plate_h` controla a altura.
- Em `medallion`, a imagem é convertida em duotone.
- O cartão `title` ignora `foot` e `label`.
- O cartão `closing` escurece nos últimos 1,4 s; não precisas de transição.
- O cartão `question` usa `foot` a 16 px; o `statement` ignora `foot`.

Bom trabalho. Produz apenas o YAML pedido.
