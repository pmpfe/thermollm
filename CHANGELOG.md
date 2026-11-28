# CHANGELOG

## v6.1 — 2026-11-28 — Cauda da voz corrigida e fac-símiles completos

**Estado:** revisão do v6 após o realizador ver os stills e analisar o áudio. Inalterados: 44 planos, 298,0 s, `OFFSET = 3`, `TOTAL = 298`, os 40 IDs e todos os `start`, L09/L13, paleta e tipografia. `build/check_congruence.py`: **140 verificações, 0 falhas** (duas novas). Fala neural real: **126,6 s** em 298 s, 40 frases a `+0%`, sem sobreposições, última a 296,64 s. Reserva espeak-ng inalterada (179,5 s).

### Corrigido

- **Áudio:** removido o `silenceremove=...areverse...` de cauda em `build/voice_neural.py`, que truncava consoantes finais. O recorte de silêncio passa a ser feito em Python com envelope RMS de 20 ms, limiar −45 dB e 50 ms de silêncio garantidos em cada extremo. Os 40 WAV terminam com os últimos 30 ms a −240 dB; as durações declaradas somam exactamente as durações dos ficheiros (126,6 s).
- **Recap:** `recap_card` passa a `text_layer(..., 1500, ...)`; a linha 2 não quebra e «— e o que não é.» fica na mesma linha (still 253,0 s).
- **Fecho:** barra de acento de S43 centrada em `W//2` (still 296,5 s).
- **S20:** `spec=True` removido (sem losango sobre o kicker); barra do título com alpha multiplicado por `a` (stills 120,3 e 123,5 s).
- **Clausius:** crop de S29 alargado para `(0.512, 0.790, 0.978, 0.958)` e `highlight` para y=0,50, cobrindo as duas leis; `draw_arrow` usa `(0.512, 0.8775, 0.978, 0.958)` para não mostrar a linha parcial superior (stills 195,0 e 202,0 s).
- **Fac-símiles:** Joule regenerado a partir de `assets/raw/_source_primary/joule_1843_p839.png` com margem superior (primeira linha inteira; still 172,5 s); Clapeyron cortado abaixo da última linha completa (still 145,0 s); `inset2` de S11 com altura 150 px, frase completa sem colisão com o label (still 51,0 s).

### Verificações e entrega

- `python3 build/check_congruence.py`: 140 OK · 0 falhas; novas verificações de cauda silenciosa e da soma das durações.
- Stills pedidos revistos em 3,0 / 10,0 / 51,0 / 63,0 / 120,3 / 123,5 / 145,0 / 169,3 / 172,5 / 181,3 / 195,0 / 202,0 / 224,0 / 240,5 / 250,5 / 253,0 / 269,5 / 280,0 / 296,5 s.
- Render final `animatic_v06b_silent.mp4` (VAAPI QP 25) e MP4 entregue remisturado com a voz neural; detalhes em `QA.md`.
- **Termos edge-tts/Azure e conformidade com a Mostra Wild continuam por confirmar** — ver `QA.md`.

---

## v6.0 — 2026-11-28 — Editorial moderno, voz Duarte e transições discretas

**Estado:** revisão pedida pelo realizador após ver o v5. 44 planos, `OFFSET = 3`, `TOTAL = 298`, os 40 IDs e todos os `start` inalterados. Guião com 327 palavras; `build/check_congruence.py`: **140 verificações, 0 falhas**. Voz entregue: `pt-PT-DuarteNeural` (edge-tts 7.3.1), as 40 frases a `+0%`, fala real de 126,6 s em 298 s, sem sobreposições, última frase a 296,64 s com `OFFSET`; reserva espeak-ng com 179,5 s. Render final com VAAPI (QP 25): 298,0 s, 1920×1080@25, H.264 VAAPI QP 25 / AAC 192 kb/s estéreo 48 kHz, 34,6 MiB, −15,9 LUFS / −1,5 dBTP. **Termos edge-tts/Azure e conformidade com a Mostra Wild continuam por confirmar** — ver `QA.md`.

### Corrigido

- **Design:** substituída a «página de atlas» por um sistema editorial: `#F4F1EA`, `#171717`, `#6C6860`, `#D04A2B`, marfim `#FAF7F0`; Space Grotesk para títulos/nomes/números/recap/fecho e Inter para notas, legendas e rodapés. EB Garamond ficou apenas dentro dos fac-símiles (imagens). Adicionados `build/fonts/SpaceGrotesk.ttf` e `OFL-SpaceGrotesk.txt`, registados como `FONTS["display"]`.
- **Sem moldura nem ruído gráfico:** removidos `engrave_page`, `paste_running_head`, `figure_mark`, `label_block` e todas as assinaturas renderizadas. Cada plano passa a ter no máximo uma legenda de duas linhas (nome 31 px + nota 21 px, barra de acento 28×3) e um único crédito de rodapé (Inter 13 px, y≈1042). Papel quase liso (grão ±1,5, gradiente de 1 %), duotone neutro, sombra suave nas chapas; sem textura multiplicada nem bordo sépia.
- **Expressões:** L09 passa a «Lazare Carnot talvez tenha procurado o limite das máquinas de vapor.» [E] e L13 a «A máquina a vapor avançou antes da teoria.» [I]. A nota de S11 é factual («engenheiro e revolucionário, 1803») e a especulação fica só na legenda falada. Não há «perguntou ao vapor» nem «aplicado a sua mecânica ao vapor».
- **Voz:** trocada a `pt-PT-RaquelNeural` (taxas lentas) por `pt-PT-DuarteNeural`, com taxas `+0%, -4%, -8%, -12%, -16%, -20%`; todas as frases cabem a `+0%`. Processamento limpo (highpass 80, lowpass 12000, presença suave a 3,2 kHz, compressão leve), sem efeitos robóticos.
- **Texto e voz de reserva:** 327 palavras (302 nas cenas 0–5 + recap; 25 nas perguntas de IA). `build/audio.py --force` regerou `timing.json` e a variante espeak-ng com as frases novas.

### Adicionado

- `transition_frame(prev, cur, a, kind)` única, usada por `transition_at` tanto no render principal como em `--stills`: `wipe` (margem suave de 180 px), `scale` (1,04→1,00 com contrazoom da imagem que sai) e `blur` (pico de 6 px a meio). Aplicação: `wipe` em S16/S22/S28, `scale` em S20/S36/S39, `blur` em S32; `paper` nos cartões de capítulo e `cut` em S00/S27. S28 usa `wipe` em vez do `cut` inicialmente previsto, para haver pelo menos duas varreduras.
- Bloco tipográfico moderno em S35 (`S = k log W` em Space Grotesk 56 px + «notação de Planck» em Inter 15 px), sem lápide de pedra. Dossiers com retrato à direita, fac-símile e tradução à esquerda, e fonte primária no rodapé numa só linha.
- Verificações novas de congruência: funções visuais removidas, ausência de `signature`/`kicker`/`dates` nos labels, conjunto e contagens de transições, `FONTS["display"]` e ficheiros Space Grotesk/OFL, `timing_neural.json` (voz, 40 frases, sobreposições, fim, taxa `0%`), expressões proibidas e recap exacto.
- Stills revistos em 3,0 / 10,0 / 25,5 / 38,0 / 51,0 / 63,0 / 69,3 / 85,0 / 116,5 / 120,3 / 123,5 / 141,5 / 169,3 / 169,5 / 181,3 / 183,0 / 190,0 / 215,0 / 240,5 / 250,5 / 269,5 / 280,0 / 296,5 s, mais 82,3 / 134,3 / 211,3 / 253,0 s. Corrigidos: colisão do contador do relógio com a legenda, legenda centrada de Clapeyron sobre o fac-símile, fórmula de Boltzmann sobre a assinatura da fotografia e entrada tardia do texto nos cartões com transição.

### Decisões e ausências

- A estimativa inicial de ~131 s de fala a `0%` não se confirmou: `pt-PT-DuarteNeural` é naturalmente mais rápido (126,6 s). Como todas as frases cabiam no intervalo reservado, não se aplicou abrandamento artificial.
- Nenhuma imagem gerada por IA; todas as fontes primárias continuam atribuídas e a licença do vídeo continua CC BY-SA 4.0.
- **Termos edge-tts/Azure e conformidade com a Mostra Wild por confirmar** — ver `QA.md`.

---

## v5.0 — 2026-11-26 — Fontes primárias, legibilidade e recap dos limites

**Estado:** revisão pedida pelo realizador após ver o v4. 44 planos, `OFFSET = 3`, `TOTAL = 298`, os 40 IDs e todos os `start` inalterados. Guião com 325 palavras; `build/check_congruence.py`: 128 verificações, 0 falhas. Voz principal mantida: `pt-PT-RaquelNeural` (edge-tts 7.3.1), 40 frases, 176,7 s de fala em 298 s, sem sobreposições; reserva espeak-ng com 178,4 s. Render final com VAAPI (QP 25): 298,0 s, 1920×1080@25, H.264/AAC estéreo 48 kHz a 192 kb/s, 61,8 MiB, −15,8 LUFS / −1,9 dBTP; vídeo re-renderizado e remisturado depois da correcção final dos recortes.

### Corrigido

- **Sobreposições:** o filete de `title_card` passou para y=330, deixando «o que é a vida?» (S13) e o subtítulo de S20 intactos; a régua de `engrave_page(side="left")` passou de x=158 para x=104, fora das etiquetas de S09/S16/S19/S26/S28. Fotogramas de 38, 51, 63, 85, 116,5 e 123,5 s conferidos.
- **Citações primárias:** novo kind `dossier` (retrato + fac-símile + trad. própria) em S07, S09, S10 e S26; S35 passa a mostrar o fac-símile de Boltzmann sem perder a lápide nem a nota de Planck. S11 acrescenta a frase de Lazare sobre choques (p. 255) e mostra a folha de 1803 inteira.
- **Lazare:** L09 reformulada como aplicação da sua mecânica ao vapor; a nota do ecrã diz agora «talvez tenha procurado o limite das máquinas de vapor», mantendo [E] e `◇`.
- **Recap e pergunta:** L33–L35 e `recap_card` passam a «Da máquina a vapor aos limites da matéria. / A termodinâmica mostra o que é possível — e o que não é. / O mesmo perguntamos à informação e às ideias.»; L36/S39 passam a «Que limites tem uma máquina que pensa?». Landauer continua como exemplo concreto de limite.
- **Load de assets:** `load_asset()` aceita caminhos já prefixados com `derived/` ou `raw/`.

### Adicionado

- Sete recortes de fontes primárias PD do Internet Archive (Vaucanson 1742 p. 22, La Mettrie 1748 p. 7, Paley 1802 p. 3, Lazare Carnot 1803 p. 255, Boltzmann 1896 p. 115, Joule 1843 p. 839 e folha de rosto de 1803 completa), com páginas originais em `assets/raw/_source_primary/` e entradas em `assets/ATTRIBUTION.csv`.
- Verificações novas de congruência: ausência de «medimos o que se perde», recap exacto, fac-símiles presentes/atribuídos, folha de 1803 e nota sobre o vapor, novos assets licenciados.
- `CONTO.md` e `CONTO.pdf` (2 páginas) actualizados com as citações e o novo recap.
- Revisão final dos recortes: todos refeitos com margem nas linhas extremas; em particular o fac-símile de Boltzmann voltou ao scan integral e já não corta o topo de «Dies ist aber zugleich…». Fotogramas de 27,5 / 38 / 45 / 172 / 240,5 s conferidos.

### Decisões e ausências

- Jaquet-Droz e Watt não publicaram a ideia narrada: sem citação primária aplicável, registado em `QA.md`. Não se inventou nada.
- A sugestão de «p. 3» para La Mettrie não corresponde ao scan de 1748; a passagem confirmada está na p. 7 e é declarada no ecrã.
- **Termos edge-tts/Azure e conformidade com a Mostra Wild continuam por confirmar** — ver `QA.md`.

---

## v4.0 — 2026-11-26 — Clareza, redundância e fecho da «máquina que pensa»

**Estado:** revisão pedida pelo realizador. 44 planos, `OFFSET = 3`, `TOTAL = 298`, os 40 IDs e todos os `start` inalterados. Guião com 319 palavras; `build/check_congruence.py`: 101 verificações, 0 falhas. Voz principal mantida: `pt-PT-RaquelNeural` (edge-tts 7.3.1), 174,7 s de fala em 298 s, sem sobreposições; variante rule-based com 176,1 s. Render final com VAAPI (`--hw`, QP 25): 298,0 s, 1920×1080@25, H.264/AAC estéreo 48 kHz a 192 kb/s, 61,3 MiB, −15,9 LUFS / −1,7 dBTP (ebur128). Fotogramas de 34,5 / 116,5 / 123,5 / 250,5 / 296,5 s revistos, além de controlos adicionais. **Termos do serviço e conformidade com a Mostra Wild por confirmar** — ver `QA.md`.

### Corrigido

- **Cames explicadas:** L06 passa a «escrevia com cames: discos que guiavam a pena» e S08 diz «cames: discos com saliências que guiam a pena · um programa gravado em metal». Nenhuma afirmação de que Jaquet-Droz inventou o computador (`research/03_automatos.md`).
- **Retrato único:** S19 usa `sadi_carnot.jpg` uma única vez, com crop integral `(0.02, 0.00, 0.98, 1.00)`; S20 deixa de usar a imagem (sépia/frio duplicado e cabelo cortado) e passa a cartão «Qual é o limite? / não o melhor motor — o teto de todas as máquinas».
- **Redundância:** L17–L20 reformuladas; a paráfrase da citação de Carnot desaparece (a tradução original fica só em L16 e no fac-símile). L29–L31 simplificadas; «dissipação» apenas no cartão S34. L31 encurtada para caber no intervalo — o ano 1852 permanece no ecrã. L33–L35 passam a ser exactamente as três linhas do cartão de recap.
- **Fecho:** S43 mostra «Falta o Carnot / da máquina que pensa.» com subtítulo em itálico a 34 px («Um modelo que revela os limites e o potencial do pensamento — humano e artificial — e o que os distingue.»). A fala longa não cabia no último intervalo; a definição ficou no cartão.
- **Voz neural:** corrigido o bug em `generate_rows` que sobrescrevia o texto novo do guião com o texto antigo do `timing.json`; o texto passa sempre de `parse_guide()`. `slot_seconds` usa `TOTAL - start - 0.30` na última frase. Sem `TTS_TEXT` especial em L30.
- **Legendas:** `render.py` aceita `--timing CAMINHO` (por omissão `build/audio/timing.json`); o vídeo entregue usa `build/audio/timing_neural.json`. L31 voltou a ter legenda.

### Adicionado

- Nota de contribuição curta e factual para todos os personagens (S06, S07, S08, S09, S10, S11, S16, S19, S23, S24, S26, S27, S28, S35).
- Dez verificações novas de congruência (retrato único, crop, cartão S20, cames, notas, subtítulo do fecho, ausência de paráfrases, recap igual à narração).

---

## v3.0 — 2026-11-26 — Refazimento: assets de fonte primária e composição

**Estado:** refazimento pedido pelo realizador após a tag `v2`. Os 44 planos, os tempos, `OFFSET = 3`, `TOTAL = 298`, `NO_SUB`, `SPEC_LINES` e as citações mantêm-se; `build/check_congruence.py` tem agora 92 verificações, todas OK. Voz inalterada. Render final com VAAPI (`--hw`, QP 25): 298,0 s, 1080p25, 62 MB, −15,9 LUFS / −2,4 dBTP; folhas de contacto de 30 s revistas. Os ficheiros anteriores ficam em `build/video_archive/` (local, não versionado).

### Adicionado

- `research/asset_upgrade_v3.md` — tabela dos 9 assets substituídos, com fontes, licenças e riscos de crop.
- Originais v2 preservados em `assets/raw/_previous_v2/` e `assets/derived/_previous_v2/`.
- `safe_bottom()` no renderizador e numeração discreta de atlas (`EST.`, `FACS.`, `FIG.`, `Q.xx`) em chapas e cartões.
- Quatro verificações novas de congruência (Paley/Romney, Carnavalet + Rijksmuseum, Boltzmann sem assinatura sobreposta, CMB não apresentado como fotografia do Big Bang).

### Corrigido

- Nove assets substituídos por versões de fonte primária, maior resolução ou mais limpas: `clapeyron.png`, `paley.jpg` (pintura de George Romney, NPG 3659, PD-Art — já não a gravura de Samuel Freeman), `boltzmann4.jpg` (fotografia de 1902, assinatura na própria imagem), `earth.jpg`, `cmb.jpg`, `guillotine.jpg` (recorte CC0 do Musée Carnavalet sem a legenda «13 août 1792»; a legenda desenhada continua «Paris, 1792»), `jaquetdroz_writer.jpg` (fotografia original 9000×12000), `derived/carnot_1824_title.png` e `derived/carnot_1824_p38_quote.png` (JP2 nativo do Internet Archive). Watt, Sadi/Lazare Carnot, Clausius, Joule, Kelvin e os restantes foram mantidos por já serem originais verificados.
- Créditos no ecrã: S03 (Musée Carnavalet/CC0 + Rijksmuseum), S10 (Romney/NPG/PD-Art), S35 (fotografia de 1902/Commons); S24 mantém «autor e data não confirmados».
- Composição: revelação progressiva de moldura e filetes, deriva suave de etiquetas, realce animado nos fac-símiles, cartões de recap/pergunta/statement/closing com espinha tipográfica em vez de espaço vazio e remoção da assinatura sobreposta em Boltzmann.

### Decisões

- Nenhum asset gerado por IA: apenas substituições PD/CC0/CC BY-SA verificadas — ver `research/asset_upgrade_v3.md` e `assets/ATTRIBUTION.csv`.
- A variante principal continua com `pt-PT-RaquelNeural` (edge-tts) e a reserva rule-based com espeak-ng. **Termos do serviço e compatibilidade com a regra «sem genAI» da Mostra Wild por confirmar** — ver `QA.md`.

---

## v0.5.0 — 2026-11-26 — Voz neural, congruência e composição

**Estado:** variante principal com voz neural; variante rule-based mantida como reserva. 4:58, 1080p25, 85 MB por ficheiro, −15,9 LUFS.

### Adicionado

- `build/voice_neural.py` — gera as 40 frases com edge-tts (`pt-PT-RaquelNeural`), escolhendo por frase a taxa mais lenta que cabe no intervalo do guião (de −42 % a −18 %); saídas em `build/audio/lines_neural/`, `final_neural.wav` e `timing_neural.json`. A voz espeak-ng continua disponível em `build/audio.py`.
- Moldura de gravura, filetes de margem e marcas de canto em todos os planos de papel; número romano da cena em filigrana discreta nos cartões e nas chapas.
- `build/check_congruence.py` — verificações que cruzam guião, tempos, planos, assets e atribuição (em v3: 92, todas a passar).

### Corrigido

- **Congruência prólogo:** o relógio de Lepaute entra aos 0:07–0:10, exactamente quando a narração fala de medir o tempo (L02); o díptico da guilhotina «Paris, 1792» / navios entra aos 0:10–0:13 com «E a imitar a vida» (L03), como previsto no guião. O campo profundo e a Terra passam a ser apenas transição silenciosa (0:13–0:19).
- **Carnot:** a narração (L16) passa a dizer «independente dos agentes empregados para a realizar», a mesma tradução do fac-símile e do `CONTO.md`; 317 palavras no total.
- **Composição:** chapas 10 % maiores e etiquetas centradas no lado vazio; medalhão de Clapeyron ampliado; assinatura de Lazare Carnot retirada da zona da legenda; cartões de pergunta/recapitulação/fecho com regras e mais equilíbrio vertical; grão e filetes mais leves.
- **Codificação:** CRF 25 / preset slow mantém o filme abaixo do limite de 100 MB por ficheiro do GitHub, sem perda perceptível na textura de papel.

### Decisões

- A pedido do realizador, a versão principal usa uma voz neural (Azure/edge-tts) porque a síntese de formantes soava robótica. **Os termos de uso do serviço e a compatibilidade com a regra «sem genAI» da Mostra Wild não estão confirmados** — ver `QA.md`. A versão com espeak-ng (`build/audio.py`) continua pronta para submissão conforme.
- A linha temporal e as legendas não mudaram: as frases neurais foram ajustadas aos mesmos intervalos, sem sobreposições (176,1 s de fala).

## v0.4.0 — 2026-11-26 — Fase 4: nova montagem, áudio e entrega

**Estado:** versão de entrega. 4:58, 1080p25, PT-PT, áudio estéreo a −16 LUFS.

### Adicionado

- `build/timeline.py` — fonte única da montagem: 44 planos, cenas, `OFFSET = 3,0`, `TOTAL = 298,0`, linhas sem legenda (`NO_SUB`) e linhas de especulação (`SPEC_LINES`).
- `build/render.py` v0.4 — sistema visual «atlas científico»: papel texturado, duotonização sépia, EB Garamond + Inter, cabeças correntes, etiquetas de placa, losangos de especulação, ken burns lento, luz e grão, transições. Camadas de texto, sombras, grão e lápides em cache; grão quase estático para não destruir a compressão H.264.
- `build/audio.py` — narração espeak-ng (`-v pt -s 128 -p 44 -g 1`), EQ e compressão suave, reverberação por convolução com resposta sintética, leito estéreo aditivo, mistura e normalização a −16 LUFS / −1,5 dBTP; `timing.json` com `offset` e durações reais.
- `build/review/stills/` — 60+ fotogramas de revisão; folhas de contacto em `build/review/`.
- `deliver/uc/CONTO.pdf` — texto de apoio composto a partir de `CONTO.md`.
- `deliver/inercia/termollm_1080p25.mp4` — novo filme, substitui o animático v0.

### Corrigido

- **Guilhotina:** a legenda passa a «Paris, 1792» (a gravura representa 13 de agosto de 1792; não 1789). O contador do relógio continua a marcar 1789, que é a Revolução, não a guilhotina.
- **Carnot:** tradução corrigida para «independente dos agentes empregados para a realizar»; o fac-símile e a tradução voltam a coincidir.
- **S29 Clausius:** recorte mais alto, com o parágrafo de contexto e as duas linhas finais realçadas; o realce já não corta a citação.
- **S34 Thomson:** recorte termina numa linha completa, sem meia-linha cortada; legenda redundante suprimida.
- **S17 Carnot:** folha de rosto sem corte lateral de «PUISSANCE» / «PROPRES».
- **S23 Clapeyron:** etiqueta e legenda deixam de colidir; figura completa, sem corte de texto.
- **S33 CMB:** etiqueta e legenda separadas; legenda escura sobre papel.
- **S04 relógio:** etiqueta fora do rodapé; placa mais baixa para não colidir com a legenda.
- **S11 collage:** assinatura de Lazare deixa de tocar no rodapé.
- **S24 Clapeyron:** medalhão a ≤300 px, como previsto no QA, e composição reequilibrada.
- **Legendas de especulação:** itálico + losango; losangos alinhados com o texto real, não com a caixa de largura fixa.
- **Recap:** linhas futuras em fantasma e filetes mais discretos, em vez de uma fórmula vazia.
- Removidas legendas redundantes dos esquemas de barras e da curva.

### Decisões

- Cartão de título de 3 s no início; todas as entradas do guião deslocadas por `OFFSET`. O guião aprovado mantém os 40 versos e os tempos relativos.
- Voz: mantém-se espeak-ng, sem genAI. A nova afinação (`-s 128 -p 44 -g 1`) é mais lenta e mais grave; a prosódia é melhorada por EQ, compressão e uma pequena sala sintética.
- Grão: reduzido e quase estático; a textura do papel já fornece o detalhe. Isto baixa o bitrate sem perder o aspecto de impressão.
- Nenhuma imagem gerada por IA; todas as placas são duotonizadas a partir de assets de domínio público / CC.

### Porquê

- O animático v0 era uma sucessão de slides com caixas de legenda bege e recortes errados. A nova montagem trata cada plano como uma página de atlas: objecto, etiqueta, nota e respiração.
- A compressão H.264 de grão animado em todos os pixéis era proibitiva; o grão estático e mais fino mantém o filme abaixo de ~250 MB sem perder textura.
- O áudio antigo tinha uma voz seca e um drone sem espaço. A convolução sintética dá distância e unifica as 40 frases.

### Pendente

- [x] Revisão final do MP4 completo (folhas de contacto de 30 s) — concluída também em v3.
- [ ] Nome do autor em `deliver/inercia/info.txt`.
- [ ] Confirmação da submissão à Inércia 2026.

---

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
