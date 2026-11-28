# STORYBOARD v6.1 — A Seta do Tempo

> **Nota de versão — v6.1 (28 nov. 2026):** revisão pedida pelo realizador. Os 44 planos, os tempos, `OFFSET = 3`, `TOTAL = 298` e os 40 IDs não mudaram. Mudaram L09 e L13; o sistema visual passa a editorial moderno (Space Grotesk + Inter), sem moldura, cabeça corrente, marcas de chapa/figura nem assinaturas renderizadas; a voz entregue é `pt-PT-DuarteNeural` com cauda corrigida (126,6 s de fala); há três transições novas e discretas. Em v6.1: recap sem quebra, barra de S43 centrada, S20 sem losango, crops de Clausius alargados e fac-símiles de Joule/Clapeyron e S11 sem linhas cortadas. Ver `QA.md`, secção «v6.1 — cauda da voz e detalhes de composição».

1920×1080, 25 fps, **298,0 s** (4:58). A montagem abre com um cartão de título de 3 s; todas as entradas do guião são deslocadas por `OFFSET = 3,0 s`. Fonte de verdade: `build/timeline.py` (planos) + `build/audio/timing_neural.json` (falas da voz entregue, passada com `--timing`) ou `build/audio/timing.json` (reserva espeak-ng). Atribuição em `assets/ATTRIBUTION.csv`.

## Sistema visual

- **Paleta:** fundo `#F4F1EA` (branco quente, quase liso), tinta `#171717`, cinza `#6C6860`, acento único `#D04A2B` (vermelho-óxido). Marfim `#FAF7F0` para texto sobre imagem.
- **Tipografia:** `Space Grotesk` em títulos, nomes, números grandes, recap, perguntas e fecho (registada como `FONTS["display"]`); `Inter` em notas, legendas faladas, rodapés e corpo. **EB Garamond não é usada em texto renderizado** — só aparece dentro dos fac-símiles (imagens). Licenças OFL em `build/fonts/`.
- **Papel e imagem:** fundo sem textura fibrosa, luz móvel ou vinheta; grão fino ±1,5 e gradiente vertical de 1 %. Duotone neutro (`#1A1816` / `#F6F2EA` / `#867E74`), sem textura multiplicada nem bordo sépia; sombra suave (alpha 38, blur 24, dy 10) para separar as chapas. Vinheta leve (18) apenas nos planos full-bleed.
- **Remoções:** sem moldura, filetes, réguas, cabeça corrente «A SETA DO TEMPO / cena», numeração `EST.`/`FACS.`/`FIG.`/`Q.` nem assinaturas renderizadas. Nenhuma moldura ou filete em volta do ecrã.
- **Legendas de plano:** no máximo um bloco de duas linhas — `name` em Space Grotesk Medium 31 px e `note` em Inter 21 px, com barra de acento 28×3 px acima. Sem `kicker`, sem `dates` em linha separada e sem nota de rodapé a repetir a narração; quando úteis, as datas entram no próprio nome. Planos full-bleed: canto inferior esquerdo, acima da legenda falada; chapas: coluna vazia; planos centrados: abaixo da imagem.
- **Crédito:** uma única linha por plano, Inter 13 px, cinza a ~55 % de opacidade, em baixo à esquerda (y≈1042); sobre imagem, marfim com halo suave. É a única informação de rodapé.
- **Legendas faladas:** Inter 34 px (Inter itálico nas frases especulativas), centradas, com halo e losango pequeno. Sincronizadas pelo `timing` escolhido + `OFFSET`; suprimidas quando o mesmo texto é cartão desenhado (`NO_SUB`).
- **FACTO vs ESPECULAÇÃO:** facto = tinta/Inter normal; especulação = itálico + losango `◇` pequeno. A legenda muda de estilo, nunca só de cor.
- **Movimento:** Ken Burns lento (≤ 8 %), `cut`, `dissolve` (0,65–1,0 s), `paper` nos cartões de capítulo, `wipe`, `scale` e `blur` (0,8 s) implementados numa única função `transition_frame`, partilhada pelo render e pelos stills. Nenhuma transição épica.

## Identificação curta das pessoas

As notas do ecrã são curtas e factuais; a contribuição de cada pessoa está na narração, não repetida em texto.

| Plano | Nome no ecrã | Nota curta |
|---|---|---|
| S06 | Brinquedos mecânicos | Vaucanson, séc. XVIII |
| S07 | Vaucanson | o pato digeridor, c. 1739 |
| S08 | Jaquet-Droz · O Escritor | — |
| S09 | La Mettrie | L’Homme machine, 1747 |
| S10 | William Paley | Natural Theology, 1802 |
| S11 | Lazare Carnot | engenheiro e revolucionário, 1803 |
| S16 | James Watt (1736–1819) | — |
| S17 | Sadi Carnot | Réflexions, 1824 |
| S19 | Sadi Carnot (1796–1832) | — |
| S23 | Clapeyron | a curva P–V, 1837 |
| S24 | Émile Clapeyron (1799–1864) | — |
| S26 | James Prescott Joule (1818–1889) | — |
| S27 | William Thomson (1824–1907) | — |
| S28 | Rudolf Clausius (1822–1888) | — |
| S35 | Ludwig Boltzmann (1844–1906) | — |
| S33 | Radiação cósmica de fundo | uma imagem observável, não uma fotografia do Big Bang |

A explicação das cames (`L06`: discos que guiavam a pena; no STORYBOARD v4: saliências que formam um programa gravado em metal) continua na narração e em `research/03_automatos.md`; não se inventou filiação técnica com o computador.

## Citações primárias no ecrã

Cada recorte mostra o original e uma tradução própria em Inter itálico; o crédito da fonte e «trad. própria» vão juntos no rodapé, numa só linha. Só domínio público; fontes e páginas exactas em `QA.md` e `assets/ATTRIBUTION.csv`.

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
| Plano | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S00 | 0:00–0:03 | — | Cartão de título: «A SETA DO TEMPO» em Space Grotesk Medium 112 px, x=120, y≈360; subtítulo Inter 30 px cinza; barra de acento acima; sem kicker nem moldura. `cut`. | — |
| S01 | 0:03–0:07 | `cmb.jpg` | Plano cheio; legenda no canto inferior esquerdo: «Radiação cósmica de fundo / ~13,8 mil milhões de anos». | L01 |
| S02 | 0:07–0:10 | `clock.jpg` | Chapa à esquerda; ano grande em Space Grotesk e identificação discreta «Pendule Lepaute / Paris, séc. XVIII» à direita; passagem «13,8» → «1789». | L02 |
| S03 | 0:10–0:13 | `guillotine.jpg` + `ship.jpg` | Díptico sem divisor: «Paris, 1792» (Carnavalet/CC0) e navegação em gravura (Rijksmuseum/CC0). | L03 |
| S04 | 0:13–0:16 | `deepfield.jpg` | Campo profundo em deriva lenta; respiração sem narração. | — |
| S05 | 0:16–0:19 | `earth.jpg` | Terra (Apollo 17), zoom-out; legenda «Terra / Apollo 17, 1972». | — |

### I. O imaginário dos autómatos — 00:19–01:09
| Plano | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S06 | 0:19–0:25 | `vaucanson_toys.jpg` | Chapa à direita com pan lento; legenda «Brinquedos mecânicos / Vaucanson, séc. XVIII». | L04 |
| S07 | 0:25–0:30 | `vaucanson_duck2.jpg` + `derived/vaucanson_1742_p22_imitation.png` | Dossier: retrato à direita, fac-símile e tradução à esquerda; rodapé com autor/página/trad. própria. | L05 |
| S08 | 0:30–0:37 | `jaquetdroz_writer.jpg` | Plano cheio; identificação «Jaquet-Droz · O Escritor»; cames explicadas na narração. | L06 |
| S09 | 0:37–0:42 | `lamettrie.jpg` + `derived/lamettrie_1748_p7_quote.png` | Dossier: retrato e citação de *L’Homme machine* (p. 7 do scan de 1748); trad. própria no rodapé. | L07 |
| S10 | 0:42–0:48 | `paley.jpg` + `derived/paley_1802_p3_watchmaker.png` | Dossier: pintura de Romney (NPG 3659) e passagem do relojoeiro (p. 3). | L08 |
| S11 | 0:48–0:55 | `lazare_carnot.jpg` + `lcarnot_1803_title.png` + `lcarnot_1803_p255_choc.png` | Colagem: retrato à direita, folha de 1803 **inteira** e frase sobre choques (p. 255) à esquerda; nota factual «engenheiro e revolucionário, 1803», sem assinatura. | L09 [E] |
| S12 | 0:55–0:59 | `jaquetdroz_writer.jpg` | Escritor desfocado e escurecido; pergunta em cartão Inter itálico, sem rosto. | L10 [E] |
| S13 | 0:59–1:09 | — | Cartão: título Space Grotesk Regular 84 px «Se uma máquina imita a vida, / o que é a vida?» e segunda pergunta Inter Light Italic 56 px «E quem a montou?» com losango; fantasma do Escritor a ~10 %. `paper`. | L11 [E] |

### II. A experiência — 01:09–01:53
| Plano | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S14 | 1:09–1:16 | `watt_painting.jpg` | Lauder, plano cheio; sem legenda de plano. `paper`. | L12 |
| S15 | 1:16–1:22 | `watt_painting.jpg` | Detalhe da oficina, zoom lento. | L13 [I] |
| S16 | 1:22–1:28 | `watt.jpg` | Retrato rectangular à direita, «James Watt (1736–1819)» na coluna vazia; `wipe`. | L14 |
| S17 | 1:28–1:37 | `carnot_1824_title.png` | Folha de rosto das *Réflexions*, 1824, chapa à esquerda; «Sadi Carnot / Réflexions, 1824». | L15 |
| S18 | 1:37–1:53 | `carnot_1824_p38_quote.png` | Fac-símile da p. 38 como herói; citação em Inter 38 px itálico; fonte + trad. própria no rodapé. | L16 |

### III. A abstração — 01:53–02:49
| Plano | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S19 | 1:53–2:00 | `sadi_carnot.jpg` | Único retrato de Sadi Carnot, crop integral (cabeça completa); «Sadi Carnot (1796–1832)». `paper`. | L17 |
| S20 | 2:00–2:07 | — | Cartão «Qual é o limite?» em Space Grotesk Medium 96 px; subtítulo Inter 30 px e kicker pequeno; sem retrato duplicado. `scale`. | L18 |
| S21 | 2:07–2:14 | `carnot_1824_p38_quote.png` | Regresso ao fac-símile, destaque na mesma frase. | L19 |
| S22 | 2:14–2:21 | — | Duas barras, quente/frio; rótulos Inter 18 px, eixos cinza, acento no traço principal. `wipe`. | L20 |
| S23 | 2:21–2:28 | `clapeyron_1837_fig1.png` | Figura do ciclo, edição inglesa de 1837, chapa centrada; legenda abaixo da imagem. | L21 |
| S24 | 2:28–2:34 | `clapeyron.png` | Retrato rectangular com barra de acento, sem círculo nem anel; «Émile Clapeyron (1799–1864)». | L22 |
| S25 | 2:34–2:49 | — | Curva P–V desenhada por código, eixos cinza e traço principal em acento; losango discreto. | L23 [I] |

### IV. As leis — 02:49–03:25
| Plano | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S26 | 2:49–2:55 | `joule2.jpg` + `derived/joule_1843_p839_equivalent.png` | Dossier: retrato e resumo de 1843 (p. 839); rodapé com fonte e trad. própria. `paper`. | L24 |
| S27 | 2:55–3:01 | `kelvin2.jpg` | Chapa à esquerda, «William Thomson (1824–1907)» à direita; `cut`. | L25 |
| S28 | 3:01–3:09 | `clausius.jpg` | Retrato à direita, «Rudolf Clausius (1822–1888)» à esquerda; `wipe`. | L26 |
| S29 | 3:09–3:19 | `clausius_quote.png` | Original alemão, 1865; destaque nas duas linhas e tradução Inter itálico. `paper`. | L27 |
| S30 | 3:19–3:25 | — | Seta fina de acento sobre o fac-símile esbatido; losango. | L28 [I] |

### V. O cosmo — 03:25–04:07
| Plano | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S31 | 3:25–3:31 | — | Partículas de duas cores a misturar-se; nunca se separam. `paper`. | — |
| S32 | 3:31–3:41 | `deepfield.jpg` | Campo profundo, deriva lenta; `blur`. | L29 |
| S33 | 3:41–3:47 | `cmb.jpg` | Chapa centrada; «Radiação cósmica de fundo / uma imagem observável, não uma fotografia do Big Bang». | L30 |
| S34 | 3:47–3:53 | `thomson_1852_p304.png` | Título de 1852 destacado; tradução «dissipação da energia mecânica». | L31 |
| S35 | 3:53–4:07 | `boltzmann4.jpg` + `derived/boltzmann_1896_p115_wahrscheinlichkeit.png` | Retrato à direita, fac-símile e tradução à esquerda; fórmula moderna por baixo do retrato: `S = k log W` em Space Grotesk 56 px + «notação de Planck» em Inter 15 px; sem pedra escura. `paper`. | L32 |

### VI. Teaser — 04:07–04:58
| Plano | Tempo | Imagem | Descrição | Voz |
|---|---|---|---|---|
| S36 | 4:07–4:16 | — | Recap, linha 1 em Space Grotesk Regular 52 px, número `01` em Inter 15 px e barra de acento à esquerda; linhas seguintes a 35 %. `scale`. | L33 |
| S37 | 4:16–4:22 | — | Recap, linha 2; sem filetes nem «RECAPITULAÇÃO». | L34 |
| S38 | 4:22–4:29 | — | Recap, linha 3. | L35 |
| S39 | 4:29–4:35 | — | Pergunta 1 em Inter Light Italic 74 px, alinhada à esquerda em x=140, y≈340, losango acima; rodapé Inter 16 px. `scale`. | L36 [E] |
| S40 | 4:35–4:41 | — | Pergunta 2, mesmo estilo. | L37 [E] |
| S41 | 4:41–4:47 | — | Pergunta 3; rodapé Shannon/Jaynes/Wheeler/Vopson. | L38 [E] |
| S42 | 4:47–4:54 | — | «Talvez o universo, ao construir-se, seja o modo de se conhecer.» em Inter Light Italic 64 px centrado, com losango; sem filetes. `paper`. | L39 [E] |
| S43 | 4:54–4:58 | — | «Falta o Carnot / da máquina que pensa.» em Space Grotesk Medium 84 px centrado; subtítulo Inter 30 px cinza e barra de acento; fade para o fundo; sem marca. `paper`. | L40 |

## Substituições preparadas

- **Voz:** cada frase em `build/audio/lines_neural/LNN.wav`, gerada por `build/voice_neural.py` com `pt-PT-DuarteNeural`; a reserva em `build/audio/lines/LNN.wav` usa espeak-ng. Para voz humana, gravar um ficheiro por ID com o mesmo nome e relançar `build/render.py --timing ...`; a montagem lê os tempos do `timing` escolhido.
- **Marca FCUL:** decidido não usar. Se for acrescentada, entra como plano autónomo antes de S43, sem alterar a narração.
- **Jaquet-Droz:** se a licença mudar, substituir `jaquetdroz_writer.jpg` por silhueta desenhada no mesmo enquadramento.
- **Clapeyron:** retrato rectangular pequeno; trocar o ficheiro mantendo o crédito «autor e data não confirmados».
- **Legendas:** desligar com `NO_SUB` em `build/timeline.py` quando o texto já existe como cartão; nunca duplicar a mesma frase no ecrã.
