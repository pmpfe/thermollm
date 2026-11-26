# CHANGELOG

## v0.3.0 — 2026-11-26 — Fase 3: animático v0 (CHECKPOINT 3)

**Estado:** CHECKPOINT 3. Vídeo entregável de 4:54, 1080p25, com áudio normalizado.

### Adicionado

- `build/config.yaml` — 44 planos com tempos, assets, paleta, tipografia e marcadores de especulação.
- `build/render.py` — composição por quadro em PIL/NumPy; duotonização sépia de todos os assets; relógio (3 s), curva P–V (4 s), partículas (6 s) = 13 s de shader.
- `build/make_audio.py`, `build/audio/ambient.wav`, `mixed.wav`, `final.wav` — drone de síntese aditiva e normalização a −14,5 LUFS.
- `build/animatic_v0.mp4` — 7350 quadros, 1920×1080, 25 fps, AAC, 46,4 MB.
- `build/contact.py` e `build/review/segmento_00..09.jpg`, `build/review/NOTAS.md` — revisão em segmentos de 30 s.
- `build/verify.py`, `build/README.md`.
- Rascunhos: `deliver/inercia/info.txt`, `deliver/uc/CONTO.md`.

### Decisões

- Voz, som e imagens sem modelos generativos; `info.txt` declara explicitamente espeak-ng e síntese aditiva.
- Removida a marca «FCUL · LEBB» do fecho (decisão do CHECKPOINT 2).
- Recorte da citação de Carnot apertado para 13 palavras em `config.yaml`, sem apagar o ficheiro original; atende ao limite ~15 palavras.
- Todos os assets passam a duotonização para cumprir a paleta restrita; assinaturas mantêm transparência.
- Legendas ganharam faixa de marfim para legibilidade; `spec: true` desenha o losango e usa itálico.

### Porquê

- O render falhou uma vez por causa de quebras de linha nas legendas (`raqm_layout`); corrigido com divisão explícita por bloco antes de medir a largura.
- O loudnorm de duas passagens não atingia −14 LUFS sem clipping devido ao alcance dinâmico da narração esparsa; passou-se a loudnorm + limitador (medido −14,6 LUFS).
- Revisão em 30 s confirmou a coerência visual e a marcação de especulação; ajustes menores ficam para a Fase 4.

### Pendente

- [ ] Aprovação do animático no CHECKPOINT 3.
- [ ] Nome do autor para `info.txt`.
- [ ] Fase 4: polimento (grão sobre imagens, deriva de luz, realce da frase de Clausius, lápide de Boltzmann), mistura final e legendas.

---

## v0.2.0 — 2026-11-26 — Fase 2: guião, storyboard e voz

**Estado:** CHECKPOINT 2. Guião fechado em 314 palavras; voz gerada; animático ainda por fazer.

### Adicionado

- `script/GUIAO.md` — 40 frases com entradas em timecode, tipo de afirmação ([F]/[I]/[E]/[T]/[NP]), ecrã e fonte por frase; contagem de palavras e distribuição temática.
- `script/STORYBOARD.md` — 41 planos, segmentos de 30 s para revisão, paleta, tipografia, marcador de especulação, orçamento de shaders (13 s ≤ 20 s) e instruções de substituição.
- `script/make_voice.py` — gera uma frase por ficheiro a partir do guião e mistura a pré-visualização; `build/audio/timing.json` e `build/audio/narration_preview.wav` (294,0 s).

### Decisões (CHECKPOINT 1)

- **B — Mostra Wild**, sem genAI: narração com espeak-ng (`pt`, `-s 130`), síntese de formantes por regras. Vozes neurais (Piper/edge) rejeitadas, mantidas só como amostras.
- Sem logótipos oficiais: no CHECKPOINT 2 o realizador decidiu retirar também a marca «FCUL · LEBB»; fecho só com texto.
- Aceites retrato de Clapeyron em medalhão e Fig. 1 da edição de 1837, declarada no ecrã.
- Licença final **CC BY-SA 4.0**, por causa da foto CC BY-SA do Escritor de Jaquet-Droz.
- Velocidade de voz baixada de 150 para 130 após medir sobreposições: ≈160 s de fala em 294 s; sem transições < 0,6 s.
- Respelling mínimo só na entrada do espeak-ng (nomes próprios); legendas e guião mantêm a grafia correcta.
- A afirmação sobre Lazare Carnot foi reformulada com «talvez» e marcada [E], para não a apresentar como citação.

### Porquê

- A regra da Inércia 2026 proíbe genAI fora da Mostra de genAI; o realizador preferiu a categoria principal e aceitou o timbre mais sintético.
- 314 palavras deixam 132 s de pausas preenchidas por som ambiente — narração esparsa como pedido, sem perder informação.
- Cada frase num ficheiro permite trocar por voz humana sem reeditar a imagem.

### Pendente / bloqueado

- [ ] Aprovação do texto e tempos no CHECKPOINT 2 (3 perguntas finais, linha de fecho, marca «FCUL · LEBB»).
- [ ] Fase 3: animático v0 com assets provisórios, som ambiente e normalização.

---

## v0.1.1 — 2026-11-26 — Amostras de voz organizadas

**Estado:** CHECKPOINT 1 — apresentação de materiais e decisões pendentes.

### Adicionado

- `script/voice_samples/` — quatro amostras da mesma frase: Piper `pt_PT-tugao-medium` (8,5 s), edge-tts Raquel (13,0 s), edge-tts Duarte (11,5 s), espeak-ng (14,7 s), mais `sample.txt` e `README.md`.

### Decisões

- Nenhuma voz escolhida ainda; a amostra Piper saiu a ≈184 ppm (rápida para o pedido "ritmo lento") — precisa de `length_scale` ≈1,35–1,5 na narração final.
- Termos de licença das vozes Piper e edge-tts ficam marcados `[NÃO CONFIRMADO]` no README; confirmar antes da submissão.

### Porquê

- O enunciado pede 2–3 vozes PT-PT com amostras. Foram geradas três vozes neurais e uma de formantes (não generativa) para permitir a escolha A/B/C da Inércia.

---

## v0.1.0 — 2026-11-26 — Fase 1: pesquisa e verificação

**Estado:** CHECKPOINT 1. Nada de guião fechado, voz ou render final ainda.

### Adicionado

- `research/00_metodo.md` — método, critérios, fontes, lacunas.
- `research/01_pessoas.md` — 8 fichas biográficas com datas, obras, citações e estado.
- `research/02_documentos.md` — 6 fichas de documentos com recortes e traduções PT-PT.
- `research/03_automatos.md` — Vaucanson, Jaquet-Droz, La Mettrie, Paley; especulação sobre Lazare marcada.
- `research/04_info_fisica.md` — termodinâmica, entropia, Landauer, Wheeler, Shannon/Jaynes, Vopson.
- `research/05_materiais.md` — inventário de assets, licenças e lacunas.
- `research/06_inercia.md` — regras da Inércia 2026 e conflito com TTS.
- `QA.md` — 36 afirmações com fonte e estado; lista de afirmações proibidas.
- `assets/ATTRIBUTION.csv` — 33 entradas (retratos, assinaturas, fac-símiles, cosmos).
- `assets/raw/` — 30+ imagens descarregadas.
- `assets/derived/` — 5 recortes de fac-símiles.
- `assets/licenses/` — metadados JSON do Commons por ficheiro.

### Decisões

- Usar **anos** de nascimento–morte no ecrã, não dias, para evitar divergências.
- Usar o fac-símile de **1803** de L. Carnot (confirmado) em vez do *Essai* de 1783 (ano ambíguo).
- Usar a **Fig. 1 da tradução de 1837** de Clapeyron, declarando a edição; o original francês de 1834 não foi localizado.
- Não usar imagens geradas por IA. TTS ainda em decisão (conflito com a Inércia).
- Licenciar o vídeo em **CC BY-SA 4.0** se a fotografia de Jaquet-Droz for usada; caso contrário, CC BY-NC-SA.

### Porquê

- A regra de IA da Inércia 2026 proíbe genAI fora da Mostra de genAI. O TTS neural é genAI. É preciso decidir antes de gravar a narração.
- O retrato de Clapeyron é de baixa resolução; o fac-símile do ciclo é mais forte visualmente.
- O artigo de Wolfram foi usado como estrutura e método, não como texto ou imagem.

### Pendente / bloqueado

- [ ] Decisão A/B/C sobre voz e categoria (ver `research/06_inercia.md`).
- [ ] Confirmar se o utilizador fornece voz humana ou logótipo oficial da UC.
- [ ] Substituir ou licenciar a fotografia de Jaquet-Droz.
- [ ] Fase 2: guião, storyboard, amostras de voz.

---

## Próximas versões previstas

- **v0.2.0** — Fase 2: guião final com tempos, storyboard, 3 amostras de voz.
- **v0.3.0** — Fase 3: animático v0 (assets provisórios, TTS temp, 1080p25).
- **v0.4.0** — Fase 4: shaders, tipografia, mistura de som, legendas.
- **v1.0.0** — Fase 5: entrega, `deliver/inercia/`, `deliver/uc/`, QA final.
