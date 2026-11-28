# GUIÃO FINAL — v6 (28 nov. 2026)

> **Nota de versão — v6 (28 nov. 2026):** revisão pedida pelo realizador: sistema visual editorial moderno (sem moldura nem etiquetas excessivas), voz neural `pt-PT-DuarteNeural` com ritmo natural, expressões sobre o vapor reformuladas e novas transições discretas. Mudaram 2 falas (L09 e L13); os 40 IDs, os stamps, os tempos e a montagem (44 planos, 298,0 s) não mudaram. Ver `QA.md`, secção «v6 — editorial moderno e voz natural».

**Título:** A Seta do Tempo — notas sobre o limite das máquinas
**Duração:** 4:58 (limite 5:00; margem 2 s). A montagem começa com um cartão de título de 3 s; todas as entradas desta tabela são relativas ao início da narração e são deslocadas +3 s no filme.
**Idioma:** português europeu (PT-PT)
**Voz:** v6 usa `pt-PT-DuarteNeural` (edge-tts 7.3.1) na variante entregue, com taxa adaptada por frase e ritmo o mais natural possível; a variante rule-based mantém espeak-ng `pt` (`-s 128 -p 44 -g 1`, sem modelos generativos). Ver `QA.md` sobre os termos da voz neural e a regra da Mostra Wild.
**Licença do vídeo:** CC BY-SA 4.0 (exigida pela fotografia CC BY-SA do Escritor de Jaquet-Droz)
**Narração:** 327 palavras (limite 380). A duração extra até 4:58 é preenchida com pausas, respiração das imagens e som ambiente — narração deliberadamente esparsa.

## Convenções de rigor

| Marca | Significado | Tratamento no ecrã |
|---|---|---|
| **[F]** | Facto verificado, fonte em `QA.md` | texto normal |
| **[I]** | Interpretação do autor, não um facto citado | itálico + marcador discreto `◇` |
| **[E]** | Especulação / hipótese | itálico + `◇` + palavra «talvez» ou «e se…» |
| **[T]** | Tradução própria de original em domínio público | original no ecrã; tradução em legenda, assinada «trad. própria» |
| **[NP]** | Não confirmado | não aparece; se aparecer, é substituído |

O marcador `◇` é um pequeno losango de acento, sempre no mesmo sítio (junto à legenda falada ou ao texto do cartão). Nunca se usa o mesmo estilo para facto e especulação.

---

## Narração e tempos

### Cena 0 — Abertura [0:00–0:15]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L01 | 0:01 | Havia o tempo antes das máquinas. | [F] | CMB → galáxias → sistema solar → Terra; ~13,8 mil milhões de anos (QA 21) |
| L02 | 0:05,5 | Depois, as máquinas aprenderam a medi-lo. | [F] | Relógio Lepaute; ponteiro acelera até 1789 |
| L03 | 0:10 | E a imitar a vida. | [F] | Guilhotina em Paris; navios; fundo sépia |

**Plano:** 0–4 s CMB; 4–7 s deep field; 7–10 s sistema solar/Terra; 10–15 s relógio + 1789.
**Identificação no ecrã:** `Radiação cósmica de fundo / ~13,8 mil milhões de anos` e `Pendule Lepaute / Paris, séc. XVIII`, com o ano 1789 em algarismo grande.

### Cena 1 — O imaginário dos autómatos [0:15–1:05]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L04 | 0:16 | No século dezoito, construíam-se pessoas de engrenagens. | [F] | `vaucanson_toys.jpg`, `jaquetdroz_writer.jpg` |
| L05 | 0:22 | O pato de Vaucanson parecia digerir; | [F] | `vaucanson_duck2.jpg` + `derived/vaucanson_1742_p22_imitation.png`; «parecia» é deliberado (QA 23 / 58) |
| L06 | 0:27 | o Escritor de Jaquet-Droz escrevia com cames: discos que guiavam a pena. | [F] | `jaquetdroz_writer.jpg`; nota no ecrã explica as cames; legenda «c. 1770 · CC BY-SA 4.0» |
| L07 | 0:34 | La Mettrie via o homem como máquina. | [F] | `lamettrie.jpg` + `derived/lamettrie_1748_p7_quote.png`; original e trad. própria; «1747–1751» (QA 25) |
| L08 | 0:39 | Paley via nela um relojoeiro. | [F] | `paley.jpg` + `derived/paley_1802_p3_watchmaker.png`; original e trad. própria; «1743–1805» (QA 26) |
| L09 | 0:45 | Lazare Carnot talvez tenha procurado o limite das máquinas de vapor. | [E] | `lazare_carnot.jpg` + `derived/lcarnot_1803_title.png` (capa inteira) + `derived/lcarnot_1803_p255_choc.png`; legenda falada em itálico com `◇`; nota factual no ecrã: «engenheiro e revolucionário, 1803» |
| L10 | 0:53 | Se uma máquina imita a vida, o que é a vida? | [F]/[I] | gravura do Escritor em fundo, sem resposta |
| L11 | 0:59 | E quem a montou? | [I] | `◇` + silêncio de 2 s |

**Nota:** a frase sobre Lazare é explicitamente inferência a partir do seu contexto de engenheiro e da pergunta que o filho formulou. Não é atribuída como citação.

### Cena 2 — A experiência [1:05–1:50]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L12 | 1:06 | Enquanto isso, uma máquina sem elegância mudava o mundo. | [F] | `watt_painting.jpg` (gradado) |
| L13 | 1:13 | A máquina a vapor avançou antes da teoria. | [I] | `◇`; gravura de fábrica / navio |
| L14 | 1:19 | Watt aperfeiçoou-a; as fábricas adoptaram-na. | [F] | `watt.jpg`; nome «James Watt (1736–1819)» (QA 4) |
| L15 | 1:25 | Em 1824, Sadi Carnot perguntou quanto pode render o calor. | [F] | `derived/carnot_1824_title.png` (QA 9) |
| L16 | 1:34 | «A potência motriz do calor é independente dos agentes empregados para a realizar». | [T] | `derived/carnot_1824_p38_quote.png`; rodapé «trad. própria · p. 38» (QA 10) |

**Pausa 1:40–1:50** só com o fac-símile e o grão de papel.

### Cena 3 — A abstração [1:50–2:45]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L17 | 1:51 | Carnot passou da prática à pergunta pelo limite. | [F] | retrato `sadi_carnot.jpg`; nome «Sadi Carnot (1796–1832)» (plano único, crop integral) |
| L18 | 1:58 | Não procurava o melhor motor, mas o teto de todas. | [F] | cartão «Qual é o limite?»; sem retrato duplicado |
| L19 | 2:04 | A resposta vinha da diferença entre quente e frio. | [F] | `derived/carnot_1824_p38_quote.png` (QA 11) |
| L20 | 2:11 | Do quente ao frio, nem toda a energia serve. | [F] | esquema abstracto: duas barras, quente/frio, sem equações |
| L21 | 2:18 | Clapeyron desenhou esse limite como uma curva fechada. | [F] | `derived/clapeyron_1837_fig1.png`; rodapé «ed. inglesa, 1837» (QA 14) |
| L22 | 2:25 | O calórico estava errado; o resultado, não. | [F] | retrato `clapeyron.png` em chapa rectangular com barra de acento (QA 12) |
| L23 | 2:31 | Descrevia a forma, não o mecanismo. | [I] | `◇`; curva P–V percorrida uma vez, 4 s |

**Nota:** a curva é desenhada por código, sem equações e sem detalhe de ciclo. Orçamento de shader: 4 s.

### Cena 4 — As leis [2:45–3:30]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L24 | 2:46 | Joule mostrou que calor e trabalho se trocam. | [F] | `joule2.jpg` + `derived/joule_1843_p839_equivalent.png`; original e trad. própria; «1818–1889» (QA 5) — sem assinatura |
| L25 | 2:52 | Thomson viu a energia a dissipar-se. | [F] | `kelvin2.jpg`; nome «William Thomson (1824–1907)» (QA 17) |
| L26 | 2:58 | Clausius deu-lhe um nome, em 1865: entropia. | [F] | `clausius.jpg`; nome «Rudolf Clausius (1822–1888)» (QA 15) |
| L27 | 3:07 | «A energia do mundo é constante. A entropia do mundo tende para um máximo». | [T] | `derived/clausius_quote.png` (p. 400); rodapé «trad. própria» (QA 16) |
| L28 | 3:16 | Uma lei com um sentido: o do tempo. | [I] | `◇`; seta fina sobre o fac-símile |

### Cena 5 — O cosmos [3:30–4:10]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L29 | 3:31 | A lei não se limita às máquinas. | [F] | `deepfield.jpg` em fundo |
| L30 | 3:38 | Vale para as estrelas e para o universo. | [F] | `cmb.jpg`; «fóssil do universo primordial», não «foto do Big Bang» |
| L31 | 3:44 | Thomson viu nisso uma tendência universal. | [F] | `derived/thomson_1852_p304.png`; «1852» e «dissipação» só no fac-símile (QA 17–18) |
| L32 | 3:50 | Boltzmann contou os modos como a energia se distribui. | [F] | `boltzmann4.jpg` + `derived/boltzmann_1896_p115_wahrscheinlichkeit.png`; bloco tipográfico «S = k log W» com nota «notação de Planck» (QA 19–20) |

**Shader 3:30–3:36 (6 s):** partículas de duas cores a misturar-se e a não voltarem a separar-se. Sem equações. Orçamento total de shaders: 4 s (cena 3) + 6 s (aqui) + 3 s (relógio, cena 0) = 13 s ≤ 20 s.

### Cena 6 — Teaser aberto [4:08–4:54]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L33 | 4:08 | Da máquina a vapor aos limites da matéria. | [F] | fundo paper; três linhas vão aparecendo, iguais à narração |
| L34 | 4:13 | A termodinâmica mostra o que é possível — e o que não é. | [F] | linha 2 |
| L35 | 4:19 | O mesmo perguntamos à informação e às ideias. | [F] | linha 3 |
| L36 | 4:26 | Que limites tem uma máquina que pensa? | [E] | `◇`; rodapé «Landauer 1961: apagar um bit tem custo mínimo» (QA 27–28) |
| L37 | 4:32 | Há um limite para o silício e para o neurónio? | [E] | `◇` |
| L38 | 4:38 | E se informação e física fossem o mesmo? | [E] | `◇`; rodapé «Shannon 1948 · Jaynes 1957 · Wheeler 1990 «it from bit» · Vopson 2022–23, hipótese contestada» (QA 29–32) |
| L39 | 4:44 | Talvez o universo, ao construir-se, seja o modo de se conhecer. | [E] | `◇`, itálico, sem imagem de IA |
| L40 | 4:51 | Falta o Carnot da máquina que pensa. | [I] | fundo vazio; subtítulo em itálico dá a definição completa, sem marca nem logótipo |

**Fecho:** sem logótipo oficial e sem marca tipográfica — o realizador optou por retirar também o placeholder «FCUL · LEBB». Se mais tarde quiser acrescentar a marca, basta um único plano em `build/render.py` (`S41`), sem alterar tempos.

---

## Distribuição do texto

| Bloco | Palavras | Percentagem |
|---|---:|---:|
| Termodinâmica e imaginário (cenas 0–5 + recap) | 302 | 92,4 % |
| IA / informação (L36–L38) | 25 | 7,6 % |
| **Total** | **327** | **100 %** |

≤ 380 palavras ✅ · IA ≤ 10 % ✅ · sem detalhe técnico do ciclo ✅ · sem imagens geradas por IA ✅

## Afirmações proibidas — respeitadas

Não se diz: «Carnot descobriu a segunda lei», «Boltzmann escreveu S = k log W», «a entropia é desordem», «Landauer prova o custo de um pensamento», «Vopson descobriu uma lei», «morte térmica observada», «o pato digeria de verdade», «Jaquet-Droz inventou o computador». Ver `QA.md`, secção própria.

## Voz — decisão e comparação

| Motor | Amostra | Duração (26 palavras) | Uso |
|---|---|---:|---|
| espeak-ng `pt` (formantes, regras) | `voice_samples/sample_espeak.wav` | 14,7 s | **voz da variante rule-based** — sem modelo generativo |
| Piper `pt_PT-tugao-medium` (VITS) | `voice_samples/sample_piper.wav` | 8,5 s | rejeitada: genAI, além de rápida (≈184 ppm) |
| edge-tts `pt-PT-RaquelNeural` | `voice_samples/edge_raquel.mp3` | 13,0 s | comparada no CHECKPOINT 1 e usada em v0.5–v5; substituída em v6 |
| edge-tts `pt-PT-RaquelNeural` (v5) | `voice_samples/sample_neural_raquel.mp3` | 14,7 s | voz principal até v5; termos por confirmar |
| edge-tts `pt-PT-DuarteNeural` (v6) | `voice_samples/edge_duarte.mp3` | 11,5 s | **voz entregue** — 40 frases a `+0%`, 81,8 s de fala; termos por confirmar |

A variante principal continua a ser `build/voice_neural.py`: `edge-tts` com `pt-PT-DuarteNeural` e a taxa mais rápida (natural) que caiba em cada intervalo do guião (`+0%`, `-4%`, … até `-20%`). Em v6 as legendas voltaram a ser actualizadas com as frases novas — o renderizador lê `build/audio/timing_neural.json` quando se passa `--timing`, e `build/audio/timing.json` regera com `build/audio.py --force` para a variante rule-based. A variante rule-based usa `espeak-ng -v pt -s 128 -p 44 -g 1` e um dicionário de **respelling apenas à entrada do espeak-ng** (p. ex. «Joule» → «Djul»); as legendas e este guião mantêm a grafia correcta. Em ambas, o áudio de cada frase é um ficheiro separado, colocado na linha temporal pelos tempos da tabela acima mais `OFFSET`; substituir por voz humana é trocar os ficheiros em `build/audio/lines/` (ou `lines_neural/`), sem alterar a montagem.

**Transparência no `info.txt`:** declara-se a voz neural da variante entregue e a variante espeak-ng; os termos do serviço e a compatibilidade com a regra «sem genAI» não estão confirmados — ver `QA.md`.

---

## CHECKPOINT 2 — aprovado

- Texto e tempos aprovados, incluindo as 3 perguntas finais e a linha de fecho.
- Marca «FCUL · LEBB» **retirada** (decisão do realizador).
- Som ambiente: síntese aditiva discreta, gerada por código — sem música épica e sem genAI.
- Seguinte: Fase 3 — animático v0 com estes assets, esta voz e este som.
