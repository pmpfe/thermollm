# GUIÃO FINAL — v0.2.0 (CHECKPOINT 2)

> **Nota de versão — refazimento v3 (26 nov. 2026):** o texto aprovado, as 40 falas, os tempos e a montagem não mudaram. O v3 alterou apenas assets e composição; ver `research/asset_upgrade_v3.md` e `QA.md`. Voz e créditos no ecrã foram revistos sem tocar em nenhuma frase.

**Título:** A Seta do Tempo — notas sobre o limite das máquinas
**Duração:** 4:58 (limite 5:00; margem 2 s). A montagem começa com um cartão de título de 3 s; todas as entradas desta tabela são relativas ao início da narração e são deslocadas +3 s no filme.
**Idioma:** português europeu (PT-PT)
**Voz:** v0.5 usa `pt-PT-RaquelNeural` (edge-tts) na variante principal, com taxa adaptada por frase; a variante rule-based mantém espeak-ng `pt` (`-s 128 -p 44 -g 1`, sem modelos generativos). Ver `QA.md` sobre os termos da voz neural e a regra da Mostra Wild.
**Licença do vídeo:** CC BY-SA 4.0 (exigida pela fotografia CC BY-SA do Escritor de Jaquet-Droz)
**Narração:** 317 palavras (limite 380). A duração extra até 4:58 é preenchida com pausas, respiração das imagens e som ambiente — narração deliberadamente esparsa.

## Convenções de rigor

| Marca | Significado | Tratamento no ecrã |
|---|---|---|
| **[F]** | Facto verificado, fonte em `QA.md` | texto normal |
| **[I]** | Interpretação do autor, não um facto citado | itálico + marcador discreto `◇` |
| **[E]** | Especulação / hipótese | itálico + `◇` + palavra «talvez» ou «e se…» |
| **[T]** | Tradução própria de original em domínio público | original no ecrã; tradução em legenda, assinada «trad. própria» |
| **[NP]** | Não confirmado | não aparece; se aparecer, é substituído |

O marcador `◇` é uma pequena losango cinzento, sempre no mesmo sítio (canto superior direito da legenda). Nunca se usa o mesmo estilo para facto e especulação.

---

## Narração e tempos

### Cena 0 — Abertura [0:00–0:15]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L01 | 0:01 | Havia o tempo antes das máquinas. | [F] | CMB → galáxias → sistema solar → Terra; ~13,8 mil milhões de anos (QA 21) |
| L02 | 0:05,5 | Depois, as máquinas aprenderam a medi-lo. | [F] | Relógio Lepaute; ponteiro acelera até 1789 |
| L03 | 0:10 | E a imitar a vida. | [F] | Guilhotina em Paris; navios; fundo sépia |

**Plano:** 0–4 s CMB; 4–7 s deep field; 7–10 s sistema solar/Terra; 10–15 s relógio + 1789.
**Legenda fixa:** «Universo ~13,8 × 10⁹ anos · 1789»

### Cena 1 — O imaginário dos autómatos [0:15–1:05]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L04 | 0:16 | No século dezoito, construíam-se pessoas de engrenagens. | [F] | `vaucanson_toys.jpg`, `jaquetdroz_writer.jpg` |
| L05 | 0:22 | O pato de Vaucanson parecia digerir; | [F] | `vaucanson_duck2.jpg`; «parecia» é deliberado (QA 55) |
| L06 | 0:27 | o Escritor de Jaquet-Droz traçava letras com cames. | [F] | `jaquetdroz_writer.jpg`; legenda «c. 1770 · CC BY-SA 4.0» |
| L07 | 0:34 | La Mettrie via o homem como máquina. | [F] | `lamettrie.jpg` + «1747–1751» (QA 25) |
| L08 | 0:39 | Paley via nela um relojoeiro. | [F] | `paley.jpg` + «1743–1805» (QA 26) |
| L09 | 0:45 | Lazare Carnot talvez tenha feito a mesma pergunta ao vapor. | [E] | `lazare_carnot.jpg` + `sig_lazare.png` + `derived/lcarnot_1803_title.png` (1803, declarado); legenda em itálico com `◇` |
| L10 | 0:53 | Se uma máquina imita a vida, o que é a vida? | [F]/[I] | gravura do Escritor em fundo, sem resposta |
| L11 | 0:59 | E quem a montou? | [I] | `◇` + silêncio de 2 s |

**Nota:** a frase sobre Lazare é explicitamente inferência a partir do seu contexto de engenheiro e da pergunta que o filho formulou. Não é atribuída como citação.

### Cena 2 — A experiência [1:05–1:50]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L12 | 1:06 | Enquanto isso, uma máquina sem elegância mudava o mundo. | [F] | `watt_painting.jpg` (gradado) |
| L13 | 1:13 | O vapor vinha à frente da teoria. | [I] | `◇`; gravura de fábrica / navio |
| L14 | 1:19 | Watt aperfeiçoou-a; as fábricas adoptaram-na. | [F] | `watt.jpg` + assinatura `sig_watt.png` + «1736–1819» (QA 4) |
| L15 | 1:25 | Em 1824, Sadi Carnot perguntou quanto pode render o calor. | [F] | `derived/carnot_1824_title.png` (QA 9) |
| L16 | 1:34 | «A potência motriz do calor é independente dos agentes empregados para a realizar». | [T] | `derived/carnot_1824_p38_quote.png`; rodapé «trad. própria · p. 38» (QA 10) |

**Pausa 1:40–1:50** só com o fac-símile e o grão de papel.

### Cena 3 — A abstração [1:50–2:45]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L17 | 1:51 | Carnot deixou de perguntar como se faz um bom motor. | [F] | retrato `sadi_carnot.jpg` + `sig_sadi.png` + «1796–1832» |
| L18 | 1:58 | Perguntou qual é o limite de qualquer motor. | [F] | o mesmo retrato, luz mais fria |
| L19 | 2:04 | A resposta não dependia do metal, nem do engenho. | [F] | `derived/carnot_1824_p38_quote.png` (QA 11) |
| L20 | 2:11 | Dependia da diferença entre o quente e o frio. | [F] | esquema abstracto: duas barras, quente/frio, sem equações |
| L21 | 2:18 | Clapeyron desenhou esse limite como uma curva fechada. | [F] | `derived/clapeyron_1837_fig1.png`; rodapé «ed. inglesa, 1837» (QA 14) |
| L22 | 2:25 | O calórico estava errado; o resultado, não. | [F] | retrato `clapeyron.png` em medalhão ≤300 px (QA 12) |
| L23 | 2:31 | Descrevia a forma, não o mecanismo. | [I] | `◇`; curva P–V percorrida uma vez, 4 s |

**Nota:** a curva é desenhada por código, sem equações e sem detalhe de ciclo. Orçamento de shader: 4 s.

### Cena 4 — As leis [2:45–3:30]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L24 | 2:46 | Joule mostrou que calor e trabalho se trocam. | [F] | `joule2.jpg` + «1818–1889» (QA 5) — sem assinatura |
| L25 | 2:52 | Thomson viu a energia a dissipar-se. | [F] | `kelvin2.jpg` + `sig_kelvin.png` + «1824–1907» (QA 17) |
| L26 | 2:58 | Clausius deu-lhe um nome, em 1865: entropia. | [F] | `clausius.jpg` + `sig_clausius.png` + «1822–1888» (QA 15) |
| L27 | 3:07 | «A energia do mundo é constante. A entropia do mundo tende para um máximo». | [T] | `derived/clausius_quote.png` (p. 400); rodapé «trad. própria» (QA 16) |
| L28 | 3:16 | Uma lei com um sentido: o do tempo. | [I] | `◇`; seta fina sobre o fac-símile |

### Cena 5 — O cosmos [3:30–4:10]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L29 | 3:31 | Se vale para um motor, vale para tudo o que muda. | [F] | `deepfield.jpg` em fundo |
| L30 | 3:38 | Vale para as estrelas. Vale para o universo. | [F] | `cmb.jpg`; «fóssil do universo primordial», não «foto do Big Bang» |
| L31 | 3:44 | Thomson escreveu que a energia mecânica se dissipa. | [F] | `derived/thomson_1852_p304.png` (QA 17–18) |
| L32 | 3:50 | Boltzmann contou os modos como a energia se distribui. | [F] | `boltzmann4.jpg`; lápide «S = k log W» com nota «notação de Planck» (QA 19–20) |

**Shader 3:30–3:36 (6 s):** partículas de duas cores a misturar-se e a não voltarem a separar-se. Sem equações. Orçamento total de shaders: 4 s (cena 3) + 6 s (aqui) + 3 s (relógio, cena 0) = 13 s ≤ 20 s.

### Cena 6 — Teaser aberto [4:08–4:54]

| ID | Entrada | Texto | Tipo | Ecrã / fonte |
|---|---|---|---|---|
| L33 | 4:08 | Nenhuma máquina real devolve tudo. | [F] | fundo paper; três linhas vão aparecendo |
| L34 | 4:13 | O limite não escolhe material nem engenho. | [F] | linha 2 |
| L35 | 4:19 | Nasceu de olhar máquinas, não de adivinhar o calor. | [F] | linha 3 |
| L36 | 4:26 | Que perdas tem uma máquina que pensa? | [E] | `◇`; rodapé «Landauer 1961: apagar um bit tem custo mínimo» (QA 27–28) |
| L37 | 4:32 | Há um limite para o silício e para o neurónio? | [E] | `◇` |
| L38 | 4:38 | E se informação e física fossem o mesmo? | [E] | `◇`; rodapé «Shannon 1948 · Jaynes 1957 · Wheeler 1990 «it from bit» · Vopson 2022–23, hipótese contestada» (QA 29–32) |
| L39 | 4:44 | Talvez o universo, ao construir-se, seja o modo de se conhecer. | [E] | `◇`, itálico, sem imagem de IA |
| L40 | 4:51 | Falta o Carnot desta máquina. | [I] | fundo vazio, uma linha de texto, sem marca nem logótipo |

**Fecho:** sem logótipo oficial e sem marca tipográfica — o realizador optou por retirar também o placeholder «FCUL · LEBB». Se mais tarde quiser acrescentar a marca, basta um único plano em `build/render.py` (`S41`), sem alterar tempos.

---

## Distribuição do texto

| Bloco | Palavras | Percentagem |
|---|---:|---:|
| Termodinâmica e imaginário (cenas 0–5 + recap) | 292 | 92,1 % |
| IA / informação (L36–L38) | 25 | 7,9 % |
| **Total** | **317** | **100 %** |

≤ 380 palavras ✅ · IA ≤ 10 % ✅ · sem detalhe técnico do ciclo ✅ · sem imagens geradas por IA ✅

## Afirmações proibidas — respeitadas

Não se diz: «Carnot descobriu a segunda lei», «Boltzmann escreveu S = k log W», «a entropia é desordem», «Landauer prova o custo de um pensamento», «Vopson descobriu uma lei», «morte térmica observada», «o pato digeria de verdade», «Jaquet-Droz inventou o computador». Ver `QA.md`, secção própria.

## Voz — decisão e comparação

| Motor | Amostra | Duração (26 palavras) | Uso |
|---|---|---:|---|
| espeak-ng `pt` (formantes, regras) | `voice_samples/sample_espeak.wav` | 14,7 s | **voz da variante rule-based** — sem modelo generativo |
| Piper `pt_PT-tugao-medium` (VITS) | `voice_samples/sample_piper.wav` | 8,5 s | rejeitada: genAI, além de rápida (≈184 ppm) |
| edge-tts `pt-PT-RaquelNeural` | `voice_samples/edge_raquel.mp3` | 13,0 s | comparada no CHECKPOINT 1; volta em v0.5 como **voz principal** a pedido do realizador |
| edge-tts `pt-PT-RaquelNeural` (v0.5) | `voice_samples/sample_neural_raquel.mp3` | 14,7 s | **voz principal** — taxa adaptada por frase; termos por confirmar |
| edge-tts `pt-PT-DuarteNeural` | `voice_samples/edge_duarte.mp3` | 11,5 s | comparada, não usada |

A variante principal (v0.5) usa `build/voice_neural.py`: `edge-tts` com `pt-PT-RaquelNeural` e a taxa mais lenta que caiba em cada intervalo do guião (176,1 s de fala em 298 s). A variante rule-based usa `espeak-ng -v pt -s 128 -p 44 -g 1` (≈176,6 s) e um dicionário de **respelling apenas à entrada do espeak-ng** (p. ex. «Joule» → «Djul»); as legendas e este guião mantêm a grafia correcta. Em ambas, o áudio de cada frase é um ficheiro separado, colocado na linha temporal pelos tempos da tabela acima mais `OFFSET`; substituir por voz humana é trocar os ficheiros em `build/audio/lines/` (ou `lines_neural/`), sem alterar a montagem.

**Transparência no `info.txt`:** declara-se a voz neural da variante entregue e a variante espeak-ng; os termos do serviço e a compatibilidade com a regra «sem genAI» não estão confirmados — ver `QA.md`.

---

## CHECKPOINT 2 — aprovado

- Texto e tempos aprovados, incluindo as 3 perguntas finais e a linha de fecho.
- Marca «FCUL · LEBB» **retirada** (decisão do realizador).
- Som ambiente: síntese aditiva discreta, gerada por código — sem música épica e sem genAI.
- Seguinte: Fase 3 — animático v0 com estes assets, esta voz e este som.
