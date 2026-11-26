# STORYBOARD v0.2.0 — A Seta do Tempo

1920×1080, 25 fps, 4:54. Tudo em `assets/`, atribuição em `assets/ATTRIBUTION.csv`.

## Sistema visual

- **Paleta:** marfim `#EDE3CF`, sépia `#6B4A2F`, tinta `#241C14`, acento único `#9C3B2E` (vermelho-óxido). O acento só aparece em: seta do tempo, marcador `◇`, e uma frase final.
- **Papel:** textura procedural suave + vinheta + grão muito leve (PIL). Sem filtros "vintage" agressivos.
- **Tipografia:** serif de época para títulos e citações (EB Garamond/Cormorant, fallback DejaVu Serif); sans pequena e discreta para rodapés de licença. Nunca mais de dois tamanhos de letra por plano.
- **FACTO vs ESPECULAÇÃO:** facto = texto normal, cor tinta; especulação/interpretação = itálico + losango `◇` na cor de acento, sempre no mesmo canto. A legenda muda de estilo, nunca só de cor (acessibilidade).
- **Movimento:** câmara lenta (pan/zoom ≤8 %), cortes secos apenas nas galerias de retratos. Nenhuma transição "epic".
- **Shaders** (programáticos, sem física pesada): relógio 3 s (cena 0), curva P–V 4 s (cena 3), partículas 6 s (cena 5) = **13 s ≤ 20 s**.

## Planos (tempo de visionamento em segmentos de 30 s)

### 00:00–00:30 — Abertura + início dos autómatos
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S01 | 0:00–0:04 | `cmb.jpg` em zoom lento; legenda «o universo tem ~13,8 × 10⁹ anos» | L01 + som ambiente grave |
| S02 | 0:04–0:07 | `deepfield.jpg`; pontos surgem um a um | silêncio |
| S03 | 0:07–0:10 | `solar.jpg` → `earth.jpg`; relógio programático (3 s) | L02 |
| S04 | 0:10–0:15 | `clock.jpg`, ponteiro dispara até 1789; `guillotine.jpg` em flash curto; `ship.jpg` | L03 |
| S05 | 0:15–0:22 | `vaucanson_toys.jpg`; depois `vaucanson_duck2.jpg` | L04, L05 |
| S06 | 0:22–0:30 | `jaquetdroz_writer.jpg`, detalhe das cames; rodapé «CC BY-SA 4.0» | L06 |

### 00:30–01:00 — Autómatos (continuação)
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S07 | 0:30–0:34 | `lamettrie.jpg`, mezzotinta, corte seco | L07 |
| S08 | 0:34–0:39 | `paley.jpg` (barra de cor inferior recortada) | L08 |
| S09 | 0:39–0:45 | `lazare_carnot.jpg` + `sig_lazare.png` + `derived/lcarnot_1803_title.png` | L09 [E], `◇` visível |
| S10 | 0:45–0:53 | Gravura do Escritor em desfoque; sem rosto humano | L10 |
| S11 | 0:53–1:05 | Fundo vazio, uma linha; 2 s de silêncio antes do corte | L11 |

### 01:00–01:30 — A experiência
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S12 | 1:05–1:13 | `watt_painting.jpg` gradado, luz baixa | L12 |
| S13 | 1:13–1:19 | `watt.jpg`, `sig_watt.png`, datas «1736–1819» | L13 [I] `◇`, L14 |
| S14 | 1:19–1:25 | `derived/carnot_1824_title.png`, esquadro, sem cortes | L15 |
| S15 | 1:25–1:36 | `derived/carnot_1824_p38_quote.png`, destaque da frase, rodapé «trad. própria · p. 38» | L16 |

### 01:30–02:00 — Experiência → abstração
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S16 | 1:36–1:50 | Mesmo fac-símile, grão de papel, luz que baixa; sem narração | ambiente |
| S17 | 1:50–1:58 | `sadi_carnot.jpg` + `sig_sadi.png` + «1796–1832» | L17, L18 |
| S18 | 1:58–2:04 | Citações da p. 38 em eco visual (sem texto novo) | L18 (cauda) |
| S19 | 2:04–2:11 | Duas barras: quente/frio; acento apenas na barra quente | L19 |

### 02:00–02:30 — A abstração
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S20 | 2:11–2:18 | `derived/clapeyron_1837_fig1.png`; rodapé «ed. inglesa, 1837» | L20, L21 |
| S21 | 2:18–2:25 | Curva P–V percorrida por código (4 s), sem equações | L21 (cauda) |
| S22 | 2:25–2:31 | `clapeyron.png` em medalhão ≤300 px, sem assinatura inventada | L22 |
| S23 | 2:31–2:45 | Curva imóvel; `◇` discreto | L23 [I] |

### 02:30–03:00 — As leis
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S24 | 2:45–2:52 | `joule2.jpg` + «1818–1889»; sem assinatura | L24 |
| S25 | 2:52–2:58 | `kelvin2.jpg` + `sig_kelvin.png` + «1824–1907» | L25 |
| S26 | 2:58–3:04 | `clausius.jpg` + `sig_clausius.png` + «1822–1888» | L26 |
| S27 | 3:07–3:16 | `clausius_quote.png`, original alemão, rodapé «trad. própria» | L27 |

### 03:00–03:30 — Fim das leis + cosmos
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S28 | 3:16–3:30 | Seta fina na cor de acento sobre o fac-símile; `◇` | L28 [I] |
| S29 | 3:30–3:36 | Partículas a misturar-se (6 s), duas cores, nunca se separam | ambiente |
| S30 | 3:36–3:44 | `deepfield.jpg`, leve deriva | L29, L30 |

### 03:30–04:00 — Cosmos
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S31 | 3:44–3:50 | `cmb.jpg`, legenda «fóssil observável, não fotografia do Big Bang» | L30 (cauda) |
| S32 | 3:50–3:56 | `derived/thomson_1852_p304.png`, destaque curto | L31 |
| S33 | 3:56–4:08 | `boltzmann4.jpg`; lápide `S = k log W` com nota «notação de Planck» | L32 |

### 04:00–04:30 — Teaser: recapitulação
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S34 | 4:08–4:13 | Fundo marfim, linha 1 aparece | L33 |
| S35 | 4:13–4:19 | Linha 2 | L34 |
| S36 | 4:19–4:26 | Linha 3 | L35 |

### 04:30–04:54 — Teaser: perguntas e fecho
| Plan | Tempo | Visual | Áudio |
|---|---|---|---|
| S37 | 4:26–4:32 | Pergunta 1, `◇`; rodapé minúsculo «Landauer 1961» | L36 [E] |
| S38 | 4:32–4:38 | Pergunta 2, `◇` | L37 [E] |
| S39 | 4:38–4:44 | Pergunta 3, `◇`; rodapé «Shannon 1948 · Jaynes 1957 · Wheeler 1990 · Vopson 2022–23, contestado» | L38 [E] |
| S40 | 4:44–4:51 | Texto em itálico, fundo vazio | L39 [E] |
| S41 | 4:51–4:54 | «Falta o Carnot desta máquina.», fundo vazio, sem marca | L40 |

## Substituições preparadas

- **Voz:** cada frase em `build/audio/lines/LNN.wav`. Para substituir por voz humana, gravar um ficheiro por ID com o mesmo nome e manter os tempos do guião. Nenhuma alteração de imagem.
- **Marca FCUL:** decidido não usar. Se for acrescentada depois, é um único plano (`S41`) e não altera tempos.
- **Jaquet-Droz:** se a licença mudar, substituir `jaquetdroz_writer.jpg` por silhueta desenhada mantendo o mesmo enquadramento.
- **Clapeyron:** retrato em medalhão pequeno; se aparecer melhor fonte, trocar o ficheiro mantendo a máscara.
