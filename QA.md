# QA — Afirmações factuais, fontes e estado

**Última actualização:** 28 nov. 2026 (v6.1).
**Legenda:** ✅ CONFIRMADO · ⚠️ CONFIRMADO COM NUANCE · ❓ NÃO CONFIRMADO · 💭 INTERPRETAÇÃO/ESPECULAÇÃO

## v6 — editorial moderno e voz natural

Pedido do realizador: uma solução de design menos clássica/vintage que concilie os recortes de museu com um tratamento livre e moderno; retirar a moldura e o excesso de etiquetas; trocar a voz por uma neural com ritmo natural; rever as expressões sobre o vapor; variar as transições sem as tornar épicas. Os 44 planos, os 298,0 s, `OFFSET = 3`, os 40 IDs, as entradas do guião, o português europeu, as fontes primárias, a licença CC BY-SA 4.0 e a ressalva sobre os termos edge-tts/Mostra Wild mantêm-se.

| Decisão | O que mudou | Verificação | Estado |
|---|---|---|---|
| Sistema visual | Fundo `#F4F1EA`, tinta `#171717`, cinza `#6C6860`, acento `#D04A2B`, marfim `#FAF7F0`; Space Grotesk em `FONTS["display"]` (`build/fonts/SpaceGrotesk.ttf` + `OFL-SpaceGrotesk.txt`) e Inter para notas/legendas/rodapés. EB Garamond só dentro dos fac-símiles (imagens). | `build/render.py`; stills de 3,0 / 10,0 / 25,5 / 51,0 / 63,0 / 123,5 / 240,5 / 296,5 s | ✅ |
| Papel e chapas | Sem textura fibrosa, luz móvel e vinheta de fundo; grão fino ±1,5 e gradiente vertical de 1 %. Duotone neutro (`#1A1816` / `#F6F2EA` / `#867E74`), sem `texture_multiply` nem bordo sépia; sombra suave (alpha 38, blur 24, dy 10) só para separar chapas. Vinheta leve (18) nos planos cheios. | `build/render.py`; stills | ✅ |
| Remoções | `engrave_page`, `paste_running_head`, `figure_mark`, `label_block` e assinaturas renderizadas foram eliminados; S35 passa a bloco tipográfico `S = k log W` (56 px) + «notação de Planck» (15 px), sem pedra escura. | verificações em `build/check_congruence.py` | ✅ |
| Legendas | Um bloco por plano: `name` em Space Grotesk Medium 31 px + `note` em Inter 21 px, com barra de acento 28×3 px acima; sem `kicker`/`dates` no label. Um único crédito por plano, Inter 13 px a ~55 % de opacidade, y≈1042. Legendas faladas em Inter 34 px, com losango pequeno nas frases especulativas. | `build/timeline.py`; stills | ✅ |
| Voz | `edge-tts` 7.3.1 com `pt-PT-DuarteNeural`, taxas `+0% → -20%` (todas as 40 frases ficaram a `+0%`); highpass 80, lowpass 12000, presença suave a 3,2 kHz e compressão leve, sem efeitos robóticos. Fala real: **126,6 s** em 298 s; 40 frases, sem sobreposições, última termina em 296,64 s (com `OFFSET`). | `build/audio/timing_neural.json`; `final_neural.wav` | ✅ (valor real abaixo da estimativa inicial de ~131 s: Duarte a 0 % é mais rápido; não se abrandou artificialmente) |
| Reserva espeak-ng | Regenerada com as frases novas: 327 palavras, 179,5 s de fala. | `build/audio/timing.json`; `build/audio.py --force` | ✅ |
| Transições | `transition_frame(prev, cur, a, kind)` partilhada pelo render e por `--stills`: `cut` (S00, S27), `paper` (S13, S14, S19, S26, S29, S31, S35, S42, S43), `wipe` (S16, S22, S28), `scale` (S20, S36, S39), `blur` (S32). Desvio documentado: S28 usa `wipe` em vez de `cut`, para cumprir o mínimo de duas varreduras; S27 mantém o corte seco. | verificações em `build/check_congruence.py`; stills de 69,3 / 82,3 / 120,3 / 134,3 / 169,3 / 181,3 / 211,3 s | ✅ |
| Expressões | L09 passa a «Lazare Carnot talvez tenha procurado o limite das máquinas de vapor.» [E]; L13 passa a «A máquina a vapor avançou antes da teoria.» [I]. Sem «perguntou ao vapor» nem «aplicado a sua mecânica ao vapor». A nota de S11 é factual («engenheiro e revolucionário, 1803»); a especulação fica na legenda falada. | `script/GUIAO.md`; verificações | ✅ |
| Narração | 327 palavras: 302 (92,4 %) nas cenas 0–5 + recap e 25 (7,6 %) nas perguntas de IA/informação. | `script/GUIAO.md`; `build/audio.py` | ✅ |
| Render e entrega | 298,0 s, 1920×1080@25, H.264 VAAPI QP 25 / AAC 192 kb/s estéreo 48 kHz, 34,6 MiB, −15,9 LUFS / −1,5 dBTP (ebur128). Fotogramas codificados inspeccionados em 63,0 / 169,5 / 240,5 / 250,5 / 296,5 s: sem moldura, cabeça corrente, `FIG.`, letras cortadas ou fórmula sobre a assinatura da fotografia. | `deliver/inercia/termollm_1080p25.mp4`; `ffprobe` | ✅ |
| Áudio entregue | Correlação 1,0 com `final_neural.wav` e 0,04 com a reserva espeak-ng; última frase a 296,64 s. | `ffmpeg` + NumPy | ✅ |
| Congruência | `python3 build/check_congruence.py`: 140 verificações, 0 falhas. Ajustes: S08 consulta L06 + STORYBOARD; `people` exige `label.name`; S11 consulta L09. Novas verificações de funções removidas, labels, transições, fontes, `timing_neural.json`, expressões e recap exacto. | `build/check_congruence.py` | ✅ |
| Termos da voz neural | Licença de uso e compatibilidade com a regra «sem genAI» da Mostra Wild continuam por confirmar; a variante espeak-ng permanece pronta. | `research/06_inercia.md` | ❓ confirmar antes de submeter |

### v6.1 — cauda da voz e detalhes de composição (28 nov. 2026)

Revisão do v6 após ver os stills e analisar o áudio; os 44 planos, os tempos, `OFFSET`, `TOTAL`, os 40 IDs, as falas L09/L13, a paleta e a tipografia não mudaram.

| Item | Correcção | Verificação | Estado |
|---|---|---|---|
| Cauda da voz | Retirado o `silenceremove` de cauda do ffmpeg, que truncava consoantes finais. O corte passa a ser feito em Python por envelope RMS (20 ms, limiar −45 dB) com 50 ms de silêncio garantidos em cada extremo. | As 40 linhas `lines_neural/LNN.wav` terminam com últimos 30 ms a −240 dB (silêncio digital); Verificação nova em `check_congruence.py` | ✅ |
| Duração da fala | Total real passou de 81,8 s para **126,6 s**; as 40 frases continuam a `+0%`, sem sobreposições, última a 296,64 s. | `timing_neural.json`; soma das durações dos WAV igual à soma declarada | ✅ |
| Recap S36–S38 | Largura de `text_layer` de 1440 → 1500 px: a linha 2 já não quebra, ficando «— e o que não é.» na mesma linha. | still 253,0 s | ✅ |
| Fecho S43 | Barra de acento centrada em `W//2` em vez de usar `lay.width` (1500). | still 296,5 s | ✅ |
| Cartão S20 | Removido `spec=True` (losango a mais); mantidos kicker e barra. Alpha da barra do título multiplicado por `a`, para não aparecer solta durante a transição. | stills 120,3 e 123,5 s | ✅ |
| Clausius S29/S30 | Crop alargado para `(0.512, 0.790/0.8775, 0.978, 0.958)`; `draw_arrow` começa abaixo da linha parcial superior e o `highlight` passa a abranger as duas leis. | stills 195,0 e 202,0 s | ✅ |
| Fac-símiles | Joule regenerado a partir do scan original com margem superior (primeira linha inteira); Clapeyron cortado abaixo da última linha completa (sem linha parcial); inset2 de S11 passou de 110 para 150 px (frase inteira). | stills 51,0 / 145,0 / 172,5 s | ✅ |
| Congruência | `python3 build/check_congruence.py`: 140 verificações, 0 falhas (duas novas: caudal < −55 dB e soma das durações). | `build/check_congruence.py` | ✅ |

**Ressalva v6.1 mantida:** a voz entregue é a neural, como pedido pelo realizador; os termos edge-tts/Azure e a regra «sem genAI» da Mostra Wild **não estão confirmados**. Em caso de dúvida, submeter a variante espeak-ng.

| # | Afirmação | Onde aparece | Fonte | Estado |
|---:|---|---|---|---|
| 1 | Lazare Carnot viveu 1753–1823 | ficha / ecrã | Wikidata Q310767; Wikipedia EN | ✅ |
| 2 | Sadi Carnot viveu 1796–1832 | ficha / ecrã | Wikidata Q181685; Wikipedia EN | ✅ |
| 3 | Clapeyron viveu 1799–1864 | ficha / ecrã | Wikidata Q313551 | ✅ |
| 4 | Watt viveu 1736–1819 | ficha / ecrã | Wikidata Q9041 | ✅ |
| 5 | Joule viveu 1818–1889 | ficha / ecrã | Wikidata Q8962 | ✅ |
| 6 | Kelvin viveu 1824–1907 | ficha / ecrã | Wikipedia EN; Britannica | ⚠️ Wikidata indica 1825 (erro); usamos 1824 |
| 7 | Clausius viveu 1822–1888 | ficha / ecrã | Wikidata Q30693 | ✅ |
| 8 | Boltzmann viveu 1844–1906 | ficha / ecrã | Wikidata Q84296 | ✅ |
| 9 | Sadi Carnot publicou as *Réflexions* em Junho de 1824, Paris, Bachelier | cena 2–3 | fac-símile IA; Wikipedia EN | ✅ |
| 10 | A frase da p. 38 diz «La puissance motrice de la chaleur est indépendante des agens mis en œuvre…» | cena 3 | fac-símile, p. 38 | ✅ |
| 11 | O resultado de Carnot não depende do material nem do engenho, só das temperaturas | cena 3 / teaser | fac-símile p. 38; Britannica “Sadi Carnot” | ✅ |
| 12 | A teoria do calórico estava errada, mas o resultado abstracto sobreviveu | cena 3 | Britannica; Wolfram 2023 | ✅ |
| 13 | Clapeyron publicou o memoir em 1834, *Journal de l’École Polytechnique*, pp. 153–190 | cena 3 | Wikipedia EN; bibliografia | ✅ |
| 14 | A Fig. 1 de Clapeyron representa o ciclo como área fechada P–V | cena 3 | fac-símile da trad. de 1837, p. 350 | ✅ (figura de 1837) |
| 15 | Clausius introduziu a palavra “entropia” em 1865 | cena 4 | Wikipedia EN; artigo de 1865 | ✅ |
| 16 | A frase final de Clausius (1865, p. 400) é «Die Energie der Welt ist constant. Die Entropie der Welt strebt einem Maximum zu.» | cena 4 | fac-símile, p. 400 | ✅ |
| 17 | Thomson publicou “On a Universal Tendency…” em 1852, *Phil. Mag.* 4, 304–306 | cena 5 | fac-símile p. 304; DOI 10.1080/14786445208647126 | ✅ |
| 18 | A segunda lei implica uma “dissipação” da energia mecânica e um possível fim térmico do universo | cena 5 | Thomson 1852; Wolfram 2023 | ✅ (extrapolação cosmológica) |
| 19 | Boltzmann deu uma interpretação estatística da entropia em 1877 | cena 5 | Wikipedia EN; Boltzmann 1877 | ✅ |
| 20 | A lápide de Boltzmann tem S = k log W; a notação com k foi consagrada por Planck | cena 5 | Wikipedia EN | ⚠️ nuance: não é a notação original de Boltzmann |
| 21 | O universo tem ~13,8 mil milhões de anos | abertura | Planck Collaboration (2018/2020), A&A 641, A6 | ✅ |
| 22 | A Revolução Francesa começa em 1789 | abertura | conhecimento histórico básico | ✅ |
| 23 | Vaucanson apresentou o pato digeridor c. 1739 | cena 1 | Britannica; Wikipedia EN | ⚠️ construção em 1738, apresentação em 1739 |
| 24 | Os autómatos de Jaquet-Droz foram construídos entre 1768 e 1774 | cena 1 | Wikipedia EN | ✅ |
| 25 | La Mettrie publicou *L’Homme machine* em 1747 | cena 1 | Wikipedia EN | ⚠️ algumas fontes indicam 1748; usar “1747” com nota |
| 26 | Paley publicou *Natural Theology* em 1802, com a analogia do relojoeiro | cena 1 | Wikipedia EN; Britannica | ✅ |
| 27 | Landauer (1961): apagar um bit dissipa pelo menos kT ln 2 | teaser | DOI 10.1147/rd.53.0183 | ✅ |
| 28 | A 300 K, esse limite é ≈ 2,9×10^-21 J por bit | teaser / rodapé | cálculo: k_B·T·ln2 | ✅ (cálculo nosso) |
| 29 | Wheeler propôs “it from bit” em 1990 | teaser | Wheeler 1990, in Zurek (ed.) | ✅ |
| 30 | Shannon (1948) e Jaynes (1957) ligam entropia e informação | teaser | DOI 10.1002/j.1538-7305.1948.tb01338.x; DOI 10.1103/physrev.106.620 | ✅ |
| 31 | Vopson propôs a “segunda lei da infodinâmica” em 2022–2023 | teaser | DOI 10.1063/5.0100358; DOI 10.1063/5.0173278 | ✅ (publicado) |
| 32 | Essa “lei” não é consenso; há críticas/reformulações publicadas | teaser | Crecraft, *Entropy* 27 (2025), 22, DOI 10.3390/e27010022 | ✅ (estatuto de hipótese) |
| 33 | A Inércia 2026 decorre de 4 a 6 de dezembro, em Almada | produção | https://2026.inercia.pt/pt/ | ✅ |
| 34 | A Mostra Wild aceita vídeos até 5 minutos | produção | https://2026.inercia.pt/pt/participate/ | ✅ |
| 35 | A Inércia 2026 não permite genAI fora da Mostra de genAI | produção | idem | ✅ (conflito com TTS — ver 06) |
| 36 | O tema da Inércia 2026 é TEMPO | produção | https://2026.inercia.pt/pt/ | ✅ |
| 37 | A gravura da guilhotina representa a Place du Carrousel, 13 de agosto de 1792 | abertura / S05 | Rijksmuseum, G.22984(2); inscrição na própria gravura | ✅ (corrigido: não é 1789) |
| 38 | O contador do relógio marca 1789 como «a revolução» | abertura / S04 | conhecimento histórico básico; não se aplica à guilhotina | ✅ (não confundir com 37) |
| 39 | A montagem tem 4:58, com 3 s de cartão de título e as entradas do guião deslocadas +3 s | produção | `build/timeline.py` (`OFFSET`, `TOTAL`) | ✅ |

## Afirmações que NÃO devem ser usadas

| Afirmação | Porquê | Alternativa |
|---|---|---|
| «Carnot descobriu a segunda lei» | Anacronismo: ele não a formulou como lei; introduziu o argumento e o limite. | «Carnot chegou ao limite que mais tarde seria lido como segunda lei.» |
| «Boltzmann escreveu S = k log W» | A notação é de Planck; a lápide é posterior. | «A lápide de Boltzmann tem S = k log W.» |
| «A entropia é desordem» | Analogia, não definição. | «A entropia mede a dispersão de energia / o número de microestados.» |
| «Landauer prova que o cérebro gasta kT ln2 por pensamento» | Landauer aplica-se a operações lógicas irreversíveis, não a cérebros. | «Apagar um bit tem um custo mínimo teórico.» |
| «Vopson descobriu uma nova lei da física» | Hipótese contestada. | «Vopson propôs, em 2022–2023, uma hipótese contestada.» |
| «A morte térmica é um facto observado» | Extrapolação cosmológica. | «Se o universo for um sistema isolado, caminha para um equilíbrio térmico.» |
| «O pato de Vaucanson digeria de verdade» | Tinha um compartimento escondido. | «Parecia digerir; o mecanismo era teatro.» |
| «Jaquet-Droz inventou o computador» | Analogia, não filiação técnica. | «O Escritor usa cames como programa; é um antepassado conceptual, não técnico.» |

## Datas divergentes (registo)

| Pessoa | Divergência | Decisão |
|---|---|---|
| Kelvin | Wikidata 1825 vs. Wikipedia/Britannica 1824 | 1824 |
| La Mettrie | 23 nov. vs. 25 dez. vs. 12 dez. 1709 | usar só 1709–1751 no ecrã |
| Paley | 14 jul. 1743 (Wikidata) vs. “julho de 1743” | usar 1743–1805 |
| L. Carnot, *Essai* | 1783 vs. 1784 | usar o fac-símile de 1803; mencionar 1783 com nota |
| Clapeyron, retrato | autor/data desconhecidos | usar em pequeno; marcar [NÃO CONFIRMADO] |

## Decisões de produção (CHECKPOINT 1 e 2)

| Item | Decisão | Verificação |
|---|---|---|
| Categoria Inércia | Mostra Wild, sem genAI | `research/06_inercia.md` |
| Narração | espeak-ng `pt`, formantes por regras; nenhum modelo generativo | `script/voice_samples/README.md` |
| Vozes neurais | comparadas no CHECKPOINT 1; em v6 a Duarte (edge-tts) é a voz da variante entregue, a pedido do realizador | `script/voice_samples/README.md`; `build/voice_neural.py` |
| Licença | CC BY-SA 4.0 | `deliver/inercia/info.txt` |
| Fig. 1 Clapeyron | tradução de 1837, declarada no ecrã | `QA.md` 14 + rodapé no vídeo |
| Recorte Carnot | 13 palavras no ecrã (`build/timeline.py`) | rampa de fac-símile |
| Logótipo UC | nenhum; retirado também o placeholder | `script/GUIAO.md` |
| Cartão de título | 3 s, sem narração; desloca todas as entradas | `build/timeline.py` |
| Voz (principal) | edge-tts `pt-PT-DuarteNeural`, taxa adaptada por frase (`+0%` a `-20%`); ver nota de conformidade abaixo | `build/voice_neural.py` |
| Voz (reserva rule-based) | espeak-ng, `-s 128 -p 44 -g 1`, sem modelos generativos | `build/audio.py` |
| Grão | fino e quase estático, para não inflacionar o bitrate | `build/render.py` |

## v0.5 — congruência e voz

| Item | Verificação | Estado |
|---|---|---|
| L02 «medir o tempo» sobre o relógio de Lepaute | S02 (0:07–0:10) mostra o relógio; contador passa a «1789» a 0:08,45 | ✅ |
| L03 «imitar a vida» sobre a guilhotina/navios | S03 (0:10–0:13) mostra o díptico; legenda «Paris, 1792» | ✅ |
| Citação de Carnot: narração, cartão e texto de apoio | todos dizem «independente dos agentes empregados para a realizar» (13 palavras) | ✅ |
| Citação de Clausius | 14 palavras, texto alemão original no ecrã | ✅ |
| Legendas desenhadas vs. duplicação | `NO_SUB` cobre todas as falas que já aparecem como cartão | ✅ |
| 44 planos contínuos, 298,0 s, sem sobreposição de falas | verificação programática em `build/timeline.py` + `timing.json` | ✅ |
| Voz neural — termos do serviço edge-tts / Azure | licença de uso e atribuição **não confirmadas**; a regra «sem genAI» da Mostra Wild pode excluí-la | ❓ confirmar antes de submeter |
| Voz neural — exactidão das 40 frases | síntese com o texto do guião; em v0.5 havia uma vírgula em L30, removida em v4 (o texto do guião é sempre o sintetizado) | ✅ |
| Versão rule-based | `build/audio.py` regenera a narração espeak-ng com os mesmos tempos | ✅ |

## v3 — assets e composição

Refazimento visual e de atribuição após a tag `v2`; guião, tempos e voz não mudaram. Detalhe completo em `research/asset_upgrade_v3.md`.

| Item | Verificação | Estado |
|---|---|---|
| Licenças dos 9 assets substituídos | `assets/ATTRIBUTION.csv`, `assets/licenses/*.json` e `research/asset_upgrade_v3.md`: PD/PD-Art/PD-USGov-NASA, CC0 (Musée Carnavalet, Rijksmuseum) e CC BY-SA 4.0 (Escritor de Jaquet-Droz) | ✅ |
| Sem genAI | apenas fontes primárias verificadas; a substituição AIP do retrato de Boltzmann foi rejeitada por licença não PD/CC | ✅ |
| Paley | pintura de George Romney, NPG 3659, PD-Art; já não é a gravura de Samuel Freeman | ✅ |
| Boltzmann | fotografia de 1902 com assinatura manuscrita na própria imagem; `sig_boltzmann.png` removido de S35, sem assinatura duplicada | ✅ |
| Crops revistos | S03 (chapa já sem a legenda «13 août 1792»), S10 (pintura de proporção diferente) e S24 (medalhão mais estreito); parâmetros em `build/timeline.py` | ✅ nos parâmetros; resultado visual no render v3 por confirmar |
| Créditos no ecrã | S03: Musée Carnavalet/CC0 + Rijksmuseum; S10: Romney/NPG/PD-Art; S35: fotografia de 1902/Commons; S24: «autor e data não confirmados» | ✅ |
| Guilhotina | recorte CC0 retira a legenda gravada; a legenda desenhada continua «Paris, 1792» | ✅ |
| Congruência | `python3 build/check_congruence.py`: 92 verificações, 0 falhas | ✅ |
| Guião e montagem | 44 planos, `OFFSET = 3`, `TOTAL = 298`, 40 frases e citações inalterados | ✅ |
| Voz | entregue `pt-PT-DuarteNeural` (edge-tts) em v6; reserva espeak-ng; sem alteração de tempos | ✅, com a ressalva abaixo |
| Render v3 | 298,0 s, 1920×1080@25, H.264 VAAPI QP 25, estéreo 48 kHz, −15,9 LUFS / −2,4 dBTP, 62 MB; folhas de contacto de 30 s revistas | ✅ |

**Ressalva mantida:** os termos de uso da voz neural edge-tts/Azure e a compatibilidade com a regra «sem genAI» da Mostra Wild **não estão confirmados**; em caso de dúvida, submeter a variante espeak-ng.

## v4 — clareza e redundância

Pedido do realizador: voz neural mantida, retrato do Carnot sem crop, sem imagens repetidas, contribuição breve de cada personagem, narração sem redundância, cames explicadas e fecho «Falta o Carnot da máquina que pensa» inteligível.

| Decisão | O que mudou | Fonte / verificação | Estado |
|---|---|---|---|
| Cames explicadas | L06 passa a «escrevia com cames: discos que guiavam a pena»; S08 diz «discos com saliências que guiam a pena · um programa gravado em metal». O Escritor tem ~6000 peças e 40 cames como programa; escreve com pena e tinta reais. É antepassado **conceptual**, não técnico, do computador. | `research/03_automatos.md`; QA 23–24 | ✅ |
| Sadi Carnot, uma vez | S19 é o único plano com `sadi_carnot.jpg`, com crop integral `(0.02, 0.00, 0.98, 1.00)`; S20 passa a cartão «Qual é o limite?», sem asset, sem sépia/frio duplicado. | `build/timeline.py`; `check_congruence.py` | ✅ |
| Sem redundância em Carnot | L17–L20 descrevem a mudança de pergunta e o papel de quente/frio. A tradução «independente dos agentes empregados para a realizar» aparece só em L16 (e no fac-símile). | QA 11–12; verificação de ocorrência única no guião | ✅ |
| Contribuições | Notas curtas e factuais em S06, S07, S08, S09, S10, S11, S16, S19, S23, S24, S26, S27, S28 e S35. | QA 23–26; `research/03_automatos.md`; `research/01_pessoas.md` | ✅ |
| Cosmo e leis | L29–L31 retiram a repetição de «vale para…» e deixam «dissipação» apenas no fac-símile S34; a frase de Thomson foi encurtada para caber no intervalo (o ano 1852 continua no cartão). | QA 17–18 | ✅ |
| Recap e fecho | L33–L35 são agora as três linhas do cartão de recap, iguais à narração; S43 mostra «Falta o Carnot / da máquina que pensa.» e, em itálico a 34 px, «Um modelo que revela os limites e o potencial do pensamento — humano e artificial — e o que os distingue.». A versão longa da fala não cabia no último intervalo, pelo que a definição ficou no cartão. | `build/render.py`; `build/timeline.py` | ✅ |
| Legendas e voz | A voz principal continua `pt-PT-RaquelNeural` (edge-tts, 7.3.1); o renderizador lê `timing_neural.json` com `--timing`. 40 frases, 174,7 s de fala em 298 s, sem sobreposições e com fim absoluto em 297,75 s. A variante espeak-ng tem 319 palavras e 176,1 s. | `build/voice_neural.py`; `timing_neural.json` | ✅ |
| Termos da voz neural | Licença de uso e compatibilidade com a regra «sem genAI» da Mostra Wild continuam por confirmar; a variante rule-based permanece pronta. | `research/06_inercia.md` | ❓ confirmar antes de submeter |
| Congruência | `python3 build/check_congruence.py`: 101 verificações, 0 falhas. | `build/check_congruence.py` | ✅ |
| Render final | 298,0 s, 1920×1080@25, H.264 VAAPI QP 25 / AAC 192 kb/s estéreo 48 kHz, 61,3 MiB, −15,9 LUFS / −1,7 dBTP (ebur128); legendas do `timing_neural.json`; fotogramas de 34,5 / 116,5 / 123,5 / 250,5 / 296,5 s inspeccionados. | `deliver/inercia/termollm_1080p25.mp4`; `ffprobe`; `build/review/stills/` | ✅ |
| Síntese neural | edge-tts 7.3.1 (actualizado a partir de 7.2.8 após erro 403 no handshake); algumas tentativas `NoAudioReceived` transitórias, todas as 40 frases sintetizadas com sucesso. | `build/voice_neural.py`; `timing_neural.json` | ✅ |

**Ressalva v4 mantida:** a voz entregue é a neural, como pedido pelo realizador; os termos edge-tts/Azure e a regra «sem genAI» da Mostra Wild **não estão confirmados**. Em caso de dúvida, submeter a variante espeak-ng.

## v5 — fontes primárias e legibilidade

Pedido do realizador: retirar traços sobre letras, acrescentar citações primárias a todos os autores, tornar clara a frase sobre Lazare, recuperar a folha de rosto de 1803 inteira e reformular o recap em termos de limites e possibilidades das transformações (com o paralelo para informação/ideias).

### Fontes primárias acrescentadas

Todas as digitalizações são de obras em domínio público no Internet Archive; os recortes e as páginas integrais estão em `assets/derived/` e `assets/raw/_source_primary/`, com atribuição em `assets/ATTRIBUTION.csv` e declaração PD em `assets/licenses/source_primary_pd.json`. As traduções são próprias e assinaladas no ecrã como «trad. própria». Todos os recortes foram refeitos com margem superior/inferior: nenhuma letra aparece cortada, incluindo a primeira linha do fac-símile de Boltzmann (revisão final em 26 nov. 2026).

| Autor / plano | Obra, scan e página | Passagem usada (original) | Estado |
|---|---|---|---|
| Vaucanson — S07 | *An Account of the Mechanism of an Automaton*, 1742 (tradução do mémoire francês de 1738), IA `b30358711`, p. 22 | «I only pretend to imitate the Mechanism of that Action» | ✅ confirma imitação, não digestão real (QA 58) |
| La Mettrie — S09 | *L’Homme machine*, publicação original 1747; scan de 1748, IA `b33001443`, **p. 7** (a sugestão de p. 3 não corresponde ao scan) | «L’Homme est une Machine si composée…» | ✅ ⚠️ edição de 1748 declarada; ano original 1747 |
| Paley — S10 | *Natural Theology*, 1802, IA `naturaltheologyo1802pale`, p. 3 | «the watch must have had a maker… an artificer» | ✅ analogia do relojoeiro (QA 26) |
| Lazare Carnot — S11 | *Principes fondamentaux de l’équilibre et du mouvement*, 1803, IA `principesfondam00carngoog`, folha de rosto + p. 255 | «toutes les fois qu’il y a choc, il y a déperdition de forces vives» | ✅ folha completa e frase incluídas |
| Joule — S26 | *On the Mechanical Equivalent of Heat*, resumo de 1843, IA `philtrans03581956`, p. 839 | «a constant relation always subsists between the two» | ✅ abstract primary confirmado |
| Boltzmann — S35 | *Vorlesungen über Gastheorie*, 1896, IA `vorlesungenberg00boltgoog`, p. 115 | «…durch blosse Abzahlung gewonnen» | ✅ contagem de modos; lápide continua assinalada como notação de Planck (QA 20) |
| Sadi, Clapeyron, Clausius, Thomson | Já em v3/v4: `carnot_1824_p38_quote.png`, `clapeyron_1837_fig1.png`, `clausius_quote.png`, `thomson_1852_p304.png` | ver QA 10, 14, 16, 17 | ✅ mantidos |

**Sem citação primária aplicável:** Jaquet-Droz (o Escritor é um objecto, não um autor de texto) e Watt (a narração fala da prática da oficina, não de uma ideia publicada por ele). Não se inventou passagem nenhuma; a contribuição de ambos continua na nota curta do ecrã e em `research/03_automatos.md` / `research/01_pessoas.md`.

### Decisões e verificações

| Item | O que mudou | Estado |
|---|---|---|
| Sobreposições | O filete de `title_card` passou para y=330 (acima do título), deixando «o que é a vida?» intacto em S13 e o subtítulo de S20 livre; a régua de `engrave_page(side="left")` passou de x=158 para x=104, fora das etiquetas de S09/S16/S19/S26/S28. | ✅ nos fotogramas |
| Lazare | L09 passa a «talvez tenha aplicado a sua mecânica ao vapor» e a nota de S11 a «talvez tenha procurado o limite das máquinas de vapor»; [E] e `◇` mantidos. | ✅ |
| Capa 1803 | Novo recorte do JP2/PDF nativo do IA, com anotação manuscrita no topo e «quartier S. André-des-Arcs» na base; `crop=(0,0,1,1)` em S11. | ✅ |
| Recap | L33–L35 e as três linhas de `recap_card` passam a falar de limites/possibilidades e do paralelo com informação e ideias; «medimos o que se perde» eliminado do guião e do renderizador. | ✅ |
| Pergunta 1 | L36 e S39: «Que limites tem uma máquina que pensa?»; Landauer continua como exemplo concreto de limite. | ✅ |
| Congruência | `python3 build/check_congruence.py`: 128 verificações, 0 falhas. | ✅ |
| Guião e voz | 325 palavras (300 + 25; 92,3 % / 7,7 %); voz principal `pt-PT-RaquelNeural`, 40 frases, 176,7 s de fala em 298 s, sem sobreposições; variante espeak-ng com 178,4 s. | ✅ |
| Render final | 298,0 s, 1920×1080@25, H.264 VAAPI QP 25 / AAC 192 kb/s estéreo 48 kHz, 61,8 MiB, −15,8 LUFS / −1,9 dBTP (ebur128); legendas do `timing_neural.json`. Fotogramas pedidos e adicionais inspeccionados, incluindo o fotograma final codificado em 240,5 s (Boltzmann sem letras cortadas). | ✅ |
| Termos da voz neural | Continuam por confirmar; a Mostra Wild pode excluí-la. | ❓ |

**Ressalva v5 mantida:** a voz entregue continua a ser a neural, como pedido pelo realizador; os termos edge-tts/Azure e a regra «sem genAI» da Mostra Wild **não estão confirmados**.

## Verificações pendentes

- Assinatura de Joule e de Clapeyron: não localizadas. **Não inventar.**
- Fac-símile francês de 1834 do diagrama de Clapeyron: não localizado. **Usar a trad. de 1837, declarada.**
- Logótipo oficial da UC/FCUL: não usar sem autorização. **Propor marca tipográfica.**
- **Termos de uso da voz neural e conformidade com a Mostra Wild: confirmar. Em caso de dúvida, submeter a variante espeak-ng.**
- Renderização e revisão final do v3: ✅ crops de Paley, Boltzmann, Clapeyron e guilhotina conferidos nos fotogramas e nas folhas de contacto; assinatura duplicada removida; créditos no ecrã correctos.
- Revisão final da versão anterior (v0.5): ✅ 298,0 s, 1080p25, estéreo 48 kHz, −15,9 LUFS / −2,4 dBTP; 85 MB por ficheiro; folhas de contacto de 30 s revistas nas duas variantes (`deliver/inercia/termollm_1080p25.mp4` e `build/animatic_v05_espeak.mp4`). A única incongruência residual era a cauda da legenda de L03 («E a imitar a vida») sobre o campo profundo, entre 0:13,5 e 0:16,0; a imagem do díptico entra com a frase, como previsto no guião.
