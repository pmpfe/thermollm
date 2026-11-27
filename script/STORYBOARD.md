# STORYBOARD v5.0 — A Seta do Tempo

> **Nota de versão — v5 (26 nov. 2026):** revisão pedida pelo realizador. Os 44 planos, os tempos, `OFFSET = 3`, `TOTAL = 298` e os 40 IDs não mudaram. Mudaram 5 falas; as legendas continuam a vir de `build/audio/timing_neural.json` com `--timing`. Filetes e régua já não cruzam letras; S07/S09/S10/S26 passam a `dossier` (retrato + fac-símile primário), S11 mostra a folha de 1803 inteira e uma frase sobre choques, S35 acrescenta o fac-símile de Boltzmann mantendo a lápide. Ver `QA.md`, secção «v5 — fontes primárias e legibilidade».

1920×1080, 25 fps, **4:58** (298 s). A montagem abre com um cartão de título
de 3 s; todas as entradas do guião são deslocadas por `OFFSET = 3,0 s`.
Fonte de verdade: `build/timeline.py` (planos) + `build/audio/timing.json`
(falas da variante rule-based) ou `build/audio/timing_neural.json` (falas da
variante neural, entregue, passada com `--timing`). Atribuição em
`assets/ATTRIBUTION.csv`.

## Sistema visual

- **Paleta:** marfim `#EDE3CF`, sépia `#6B4A2F`, tinta `#241C14`, acento
  único `#9C3B2E` (vermelho-óxido). O acento aparece só na seta do tempo, no
  losango `◇` de especulação e no fecho.
- **Papel:** textura procedural, vinheta e grão estático muito leve (PIL).
  Sem filtros «vintage» agressivos.
- **Tipografia:** EB Garamond para títulos, citações e corpo; Inter para
  cabeçalhos correntes, etiquetas de chapa e notas de licença. Máximo de dois
  tamanhos por plano.
- **Chapas:** imagens tratadas em duotone sépia/tinta, com margem de papel,
  filete, etiqueta de chapa (`kicker` / nome / data) e número de plano.
- **FACTO vs ESPECULAÇÃO:** facto = texto em tinta; especulação = itálico +
  losango `◇` no canto inferior direito. A legenda muda de estilo, nunca só
  de cor (acessibilidade).
- **Movimento:** Ken Burns lento (pan/zoom ≤ 8 %), dissoluções de 0,65–1,0 s,
  cortes secos só entre retratos da mesma série. Nenhuma transição «épica».
- **Legendas:** quebradas por frase, sincronizadas pelo `timing` escolhido +
  `OFFSET`; suprimidas quando o mesmo texto é cartão desenhado (`NO_SUB`).
  Em v4, L31 voltou a ter legenda: a narração já não repete o fac-símile.

## Contribuições em uma frase (notas no ecrã)

Cada personagem leva uma nota curta e factual, verificada em `QA.md` e em
`research/03_automatos.md`; as notas não inventam filiações técnicas.

| Plano | Personagem | Nota |
|---|---|---|
| S06 | Vaucanson | brinquedos que imitavam gestos e funções |
| S07 | Vaucanson | simulava a digestão com um mecanismo oculto |
| S08 | Jaquet-Droz | cames: discos com saliências que guiam a pena · um programa gravado em metal |
| S09 | La Mettrie | L’Homme machine (1747): o homem como máquina |
| S10 | Paley | Natural Theology (1802): a analogia do relojoeiro |
| S11 | Lazare Carnot | talvez tenha procurado o limite das máquinas de vapor |
| S16 | Watt | aperfeiçoou a máquina a vapor para as fábricas |
| S19 | Sadi Carnot | formulou o limite do rendimento do calor |
| S23–S24 | Clapeyron | traduziu o argumento numa curva P–V fechada / deu forma gráfica ao ciclo |
| S26 | Joule | mostrou que calor e trabalho são equivalentes |
| S27 | Thomson | formulou a dissipação da energia mecânica (1852) |
| S28 | Clausius | introduziu a palavra entropia em 1865 |
| S35 | Boltzmann | contou os modos de distribuir a energia (1877) |

## Citações primárias no ecrã

Cada recorte mostra o original, uma tradução própria em itálico e o rodapé com autor, obra, ano e página. Só domínio público; fontes e páginas exactas em `QA.md` (v5) e `assets/ATTRIBUTION.csv`.

| Plano | Recorte | Original / página |
|---|---|---|
| S07 | `vaucanson_1742_p22_imitation.png` | Vaucanson, 1742, p. 22 — «I only pretend to imitate the Mechanism…» |
| S09 | `lamettrie_1748_p7_quote.png` | La Mettrie, scan de 1748 (original de 1747), p. 7 — «L’Homme est une Machine…» |
| S10 | `paley_1802_p3_watchmaker.png` | Paley, 1802, p. 3 — «the watch must have had a maker…» |
| S11 | `lcarnot_1803_title.png` + `lcarnot_1803_p255_choc.png` | Carnot, 1803, folha inteira e p. 255 — «choc… déperdition de forces vives» |
| S18/S21 | `carnot_1824_p38_quote.png` | Sadi Carnot, 1824, p. 38 |
| S23 | `clapeyron_1837_fig1.png` | Clapeyron, ed. inglesa de 1837, p. 350 |
| S26 | `joule_1843_p839_equivalent.png` | Joule, 1843, p. 839 — «a constant relation…» |
| S29 | `clausius_quote.png` | Clausius, 1865, p. 400 |
| S34 | `thomson_1852_p304.png` | Thomson, 1852, p. 304 |
| S35 | `boltzmann_1896_p115_wahrscheinlichkeit.png` | Boltzmann, 1896, p. 115 — «durch blosse Abzahlung gewonnen» |

Jaquet-Droz e Watt não publicaram a ideia narrada: não há citação primária aplicável e não se inventou nenhuma.

## Planos

### Prólogo — 00:00–00:19
| Plan | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S00 | 0:00–0:03 | — | Cartão de título: «A SETA DO TEMPO / notas sobre o limite das máquinas», papel texturado | — |
| S01 | 0:03–0:07 | `cmb.jpg` | Radiação cósmica de fundo, duotone, etiqueta «~13,8 mil milhões de anos» | L01 |
| S02 | 0:07–0:10 | `clock.jpg` | Relógio Lepaute em chapa à esquerda; mostrador avança de «13,8» para «1789» durante a fala | L02 |
| S03 | 0:10–0:13 | `guillotine.jpg` + `ship.jpg` | Díptico: «Paris, 1792» (Musée Carnavalet/CC0, recorte sem a legenda gravada «13 août 1792») e a navegação em gravura (Rijksmuseum/CC0), com a fala «E a imitar a vida» | L03 |
| S04 | 0:13–0:16 | `deepfield.jpg` | Campo profundo em deriva lenta; respiração sem narração | — |
| S05 | 0:16–0:19 | `earth.jpg` | Terra (Apollo 17), zoom-out; transição para os autómatos | — |

### I. O imaginário dos autómatos — 00:19–01:09
| Plan | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S06 | 0:19–0:25 | `vaucanson_toys.jpg` | Brinquedos mecânicos de Vaucanson, chapa à direita, pan; nota «imitavam gestos e funções» | L04 |
| S07 | 0:25–0:30 | `vaucanson_duck2.jpg` + `derived/vaucanson_1742_p22_imitation.png` | Dossier: interior do pato e citação de 1742 («só pretendo imitar o mecanismo dessa acção»); trad. própria | L05 |
| S08 | 0:30–0:37 | `jaquetdroz_writer.jpg` | O Escritor de Jaquet-Droz, plano cheio; nota explica as cames (saliências que guiam a pena; programa gravado em metal) | L06 |
| S09 | 0:37–0:42 | `lamettrie.jpg` + `derived/lamettrie_1748_p7_quote.png` | Dossier: retrato e citação de *L’Homme machine* (p. 7 do scan de 1748); trad. própria | L07 |
| S10 | 0:42–0:48 | `paley.jpg` + `derived/paley_1802_p3_watchmaker.png` | Dossier: retrato de Romney (NPG 3659) e passagem do relojoeiro (p. 3); trad. própria | L08 |
| S11 | 0:48–0:55 | `lazare_carnot.jpg` + `lcarnot_1803_title.png` + `lcarnot_1803_p255_choc.png` | Colagem com assinatura, folha de 1803 **inteira** e frase sobre choques (p. 255); nota «talvez tenha procurado o limite das máquinas de vapor», `◇` | L09 [E] |
| S12 | 0:55–0:59 | `jaquetdroz_writer.jpg` | Escritor em desfoque e luz baixa; pergunta em cartão, sem rosto | L10 [E] |
| S13 | 0:59–1:09 | — | Cartão: «Se uma máquina imita a vida, o que é a vida? / E quem a montou?», `◇`; acento passa para acima do título, sem riscar letras | L11 [E] |

### II. A experiência — 01:09–01:53
| Plan | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S14 | 1:09–1:16 | `watt_painting.jpg` | Lauder, «James Watt and the Steam Engine», plano cheio | L12 |
| S15 | 1:16–1:22 | `watt_painting.jpg` | Detalhe da oficina, zoom lento | L13 [I] |
| S16 | 1:22–1:28 | `watt.jpg` + `sig_watt.png` | Retrato de Watt, «1736–1819», chapa à direita | L14 |
| S17 | 1:28–1:37 | `carnot_1824_title.png` | Folha de rosto das *Réflexions*, 1824, chapa à esquerda | L15 |
| S18 | 1:37–1:53 | `carnot_1824_p38_quote.png` | Fac-símile da p. 38; frase destacada; tradução «independente dos agentes empregados para a realizar» | L16 |

### III. A abstração — 01:53–02:49
| Plan | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S19 | 1:53–2:00 | `sadi_carnot.jpg` + `sig_sadi.png` | Único retrato de Sadi Carnot, «1796–1832», crop integral (cabeça completa); nota sobre o limite do rendimento do calor | L17 |
| S20 | 2:00–2:07 | — | Cartão «Qual é o limite?» / «não o melhor motor — o teto de todas as máquinas», kicker «a pergunta de Carnot»; sem retrato duplicado | L18 |
| S21 | 2:07–2:14 | `carnot_1824_p38_quote.png` | Regresso ao fac-símile, destaque na mesma frase | L19 |
| S22 | 2:14–2:21 | — | Duas barras, quente/frio; acento só na quente | L20 |
| S23 | 2:21–2:28 | `clapeyron_1837_fig1.png` | Figura do ciclo, edição inglesa de 1837, chapa centrada | L21 |
| S24 | 2:28–2:34 | `clapeyron.png` | Medalhão ≤ 300 px, sem assinatura inventada | L22 |
| S25 | 2:34–2:49 | — | Curva P–V desenhada por código; `◇` discreto | L23 [I] |

### IV. As leis — 02:49–03:25
| Plan | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S26 | 2:49–2:55 | `joule2.jpg` + `derived/joule_1843_p839_equivalent.png` | Dossier: retrato e resumo de 1843 (p. 839) — «relação constante»; trad. própria | L24 |
| S27 | 2:55–3:01 | `kelvin2.jpg` + `sig_kelvin.png` | Thomson, «1824–1907», chapa à esquerda | L25 |
| S28 | 3:01–3:09 | `clausius.jpg` + `sig_clausius.png` | Clausius, «1822–1888», corte seco | L26 |
| S29 | 3:09–3:19 | `clausius_quote.png` | Original alemão, 1865; duas linhas destacadas; tradução «14 palavras» | L27 |
| S30 | 3:19–3:25 | — | Seta fina de acento sobre o fac-símile; `◇` | L28 [I] |

### V. O cosmo — 03:25–04:07
| Plan | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S31 | 3:25–3:31 | — | Partículas de duas cores a misturar-se; nunca se separam | — |
| S32 | 3:31–3:41 | `deepfield.jpg` | Campo profundo, deriva lenta | L29 |
| S33 | 3:41–3:47 | `cmb.jpg` | CMB em chapa centrada; nota «imagem observável, não fotografia do Big Bang» | L30 |
| S34 | 3:47–3:53 | `thomson_1852_p304.png` | Título de 1852 destacado; tradução «dissipação da energia mecânica»; L31 tem legenda própria («tendência universal»), sem repetir o cartão | L31 |
| S35 | 3:53–4:07 | `boltzmann4.jpg` + `derived/boltzmann_1896_p115_wahrscheinlichkeit.png` | Boltzmann, fotografia de 1902; fac-símile de 1896 (p. 115, «por simples contagem»); lápide `S = k log W`, nota «notação de Planck» | L32 |

### VI. Teaser — 04:07–04:58
| Plan | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S36 | 4:07–4:16 | — | Recapitulação, linha 1: «Da máquina a vapor aos limites da matéria.» | L33 |
| S37 | 4:16–4:22 | — | Recapitulação, linha 2: «A termodinâmica mostra o que é possível — e o que não é.» | L34 |
| S38 | 4:22–4:29 | — | Recapitulação, linha 3: «O mesmo perguntamos à informação e às ideias.» | L35 |
| S39 | 4:29–4:35 | — | Pergunta 1: «Que limites tem uma máquina que pensa?», `◇`; rodapé «Landauer, 1961» | L36 [E] |
| S40 | 4:35–4:41 | — | Pergunta 2, `◇` | L37 [E] |
| S41 | 4:41–4:47 | — | Pergunta 3, `◇`; rodapé Shannon/Jaynes/Wheeler/Vopson | L38 [E] |
| S42 | 4:47–4:54 | — | «Talvez o universo, ao construir-se, seja o modo de se conhecer», itálico, `◇` | L39 [E] |
| S43 | 4:54–4:58 | — | «Falta o Carnot / da máquina que pensa.»; subtítulo em itálico: «Um modelo que revela os limites e o potencial do pensamento — humano e artificial — e o que os distingue.»; sem marca | L40 |

## Substituições preparadas

- **Voz:** cada frase em `build/audio/lines/LNN.wav`, gerada por
  `build/audio.py` (espeak-ng, sem modelos generativos). Para voz humana,
  gravar um ficheiro por ID com o mesmo nome e relançar `build/render.py`;
  a montagem lê os tempos de `build/audio/timing.json`.
- **Marca FCUL:** decidido não usar. Se for acrescentada, entra como plano
  autónomo antes de S43, sem alterar a narração.
- **Jaquet-Droz:** se a licença mudar, substituir `jaquetdroz_writer.jpg` por
  silhueta desenhada no mesmo enquadramento.
- **Clapeyron:** retrato em medalhão pequeno; trocar o ficheiro mantendo a
  máscara e o crédito «autor e data não confirmados».
- **Legendas:** desligar com `NO_SUB` em `build/timeline.py` quando o texto
  já existe como cartão; nunca duplicar a mesma frase no ecrã.
