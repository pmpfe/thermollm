# Build — como renderizar

Para descrever o filme num YAML legível e validá-lo antes de renderizar, ver
`build/DEMO.md` (`demo/seta-do-tempo.yaml` + `build/demo.py export|validate|resolve|build`).
Render paralelo: `python3 build/demo.py build --jobs 4 --hw` ou
`python3 build/render_parallel.py --jobs 4` (7450 frames exactos; 31,6 fps no filme completo).

## Comando único

```bash
python3 build/render.py
```

Gera `build/animatic_v06.mp4`: 1920×1080, 25 fps, 298,0 s, H.264/AAC, áudio estéreo a −16 LUFS / −1,5 dBTP (variante espeak-ng). A variante entregue usa a voz neural com `--timing build/audio/timing_neural.json`. Em v6 o guião tem 327 palavras e as verificações de congruência são 138 (0 falhas).

O comando chama automaticamente `build/audio.py`, que:
1. gera as 40 frases com espeak-ng (`-v pt -s 128 -p 44 -g 1`) a partir de `script/GUIAO.md`;
2. aplica EQ, compressão suave e uma pequena reverberação por convolução;
3. coloca cada frase em `start + OFFSET` (3 s de cartão de título);
4. soma um leito estéreo de síntese aditiva determinística;
5. escreve `narration.wav`, `ambient.wav`, `mixed.wav` e `final.wav`.

## Ficheiros

| Ficheiro | Função |
|---|---|
| `timeline.py` | fonte única: 44 planos, cenas, `OFFSET = 3,0`, `TOTAL = 298,0`, `NO_SUB`, `SPEC_LINES` |
| `render.py` | composição quadro a quadro (PIL/NumPy) + ffmpeg |
| `audio.py` | voz espeak-ng, reverberação, ambiente, mistura e normalização |
| `voice_neural.py` | voz edge-tts `pt-PT-DuarteNeural` da variante entregue (texto sempre do guião, sem `TTS_TEXT`) |
| `make_conto_pdf.py` | compõe `deliver/uc/CONTO.pdf` a partir de `CONTO.md` |
| `fonts/` | Space Grotesk (`display`) + Inter, com licenças OFL |
| `contact.py` | folhas de contacto de 30 s em `build/review/` |
| `check_congruence.py` | cruza guião, tempos, planos, assets e atribuição; 140 verificações (v6.1) |
| `perf_demo/check_demo_engine.py` | harness de configurabilidade do YAML do demo (sem renders) |
| `audio/timing.json` | ID, entrada relativa, duração, texto e colocação absoluta de cada frase (espeak-ng) |
| `audio/timing_neural.json` | mesmos campos para a voz neural entregue; lido com `--timing` |
| `perf_demo/check_repo_clean.py` | checador estático de limpeza: paths removidos, assets do YAML, atribuição e referências obsoletas em `.py` |

`config.yaml` (animático v0), `make_audio.py` e `verify.py` foram removidos na
limpeza v6.2, tal como os arquivos locais `build/video_archive/`,
`assets/raw/_previous_v2/`, `assets/derived/_previous_v2/` e
`assets/raw/_rejected/`. O registo histórico continua em `CHANGELOG.md`; a fonte
de verdade actual é `assets/raw/_source_primary/` (com `assets/raw/` e
`assets/derived/`) e `assets/ATTRIBUTION.csv`.

## Testes e revisão

```bash
python3 build/render.py --seconds 12 --no-audio                 # teste rápido
python3 build/render.py --start 87 --seconds 2 --no-audio
python3 build/render.py --stills 3.0,10.0,25.5,63.0,69.3,120.3,169.3,181.3,240.5,250.5,269.5,296.5 \
    --no-audio --timing build/audio/timing_neural.json            # fotogramas v6
python3 build/contact.py --video build/animatic_v06_silent.mp4  # folhas de 30 s
python3 build/check_congruence.py                               # guião ↔ imagem ↔ áudio
python3 build/perf_demo/check_repo_clean.py                     # limpeza e paths (sem renders)
```

## Refazimento v3 (26 nov. 2026)

- Nove assets substituídos por fontes primárias e composição revista (revelação de moldura, deriva de etiquetas, numeração `EST.`/`FACS.`/`FIG.`/`Q.xx`, `safe_bottom()`, realce nos fac-símiles, espinha tipográfica nos cartões). Fontes, licenças e riscos de crop em `research/asset_upgrade_v3.md`.
- Originais v2 foram preservados até à limpeza v6.2; os arquivos locais (`assets/raw/_previous_v2/`, `assets/derived/_previous_v2/` e `build/video_archive/`) foram removidos. A fonte de verdade actual é `assets/raw/_source_primary/` e `assets/ATTRIBUTION.csv`; o histórico permanece em `research/asset_upgrade_v3.md` e `CHANGELOG.md`.
- 44 planos, tempos, `OFFSET = 3`, `TOTAL = 298`, `NO_SUB`, `SPEC_LINES`, guião e citações inalterados; 92 verificações de congruência, todas OK.
- O vídeo v3 já foi renderizado com VAAPI: `deliver/inercia/termollm_1080p25.mp4` (voz neural) e `build/animatic_v03_espeak.mp4` (variante rule-based), ambos 298,0 s / 1080p25 / −15,9 LUFS.

## Refazimento v4 (26 nov. 2026)

- Guião com 319 palavras; 13 falas reformuladas, sem redundância na citação de Carnot; L31 e L40 encurtadas para caberem nos intervalos.
- `render.py --timing CAMINHO` escolhe o ficheiro de legendas; por omissão continua a ser `build/audio/timing.json`.
- S19: único retrato de Sadi Carnot (crop integral); S20: cartão; S43: subtítulo de definição em itálico; recap L33–L35 igual à narração.
- `generate_rows` já não sobrescreve o texto do guião com o `timing.json`; a última frase usa `TOTAL - start - 0,30` como slot.
- 44 planos e tempos inalterados; 101 verificações de congruência, todas OK.

## Revisão v5 (26 nov. 2026)

- 325 palavras; 5 falas reformuladas (L09 e L33–L36). Recap e pergunta 1 alinhados com limites/possibilidades.
- `dossier` em S07/S09/S10/S26: retrato + fac-símile PD do IA + tradução própria; S11 com folha de 1803 inteira e frase sobre choques; S35 com fac-símile e lápide mantidas.
- Acentos/réguas reposicionados para não riscar letras; `load_asset()` aceita caminhos `derived/` e `raw/`.
- 44 planos e tempos inalterados; 128 verificações de congruência, todas OK.
- Novos recortes e páginas originais em `assets/derived/` e `assets/raw/_source_primary/`; ver `QA.md` v5.

## Variante com voz neural (entregue)

```bash
pip install edge-tts
python3 build/audio.py --force                      # timing.json com as frases novas
PYTHONPATH=<dir-com-edge-tts-7.3.1> python3 build/voice_neural.py --voice pt-PT-DuarteNeural --force
# Codificação por hardware (VAAPI, disponível nesta máquina):
python3 build/render.py --no-audio --hw --crf 25 \
    --timing build/audio/timing_neural.json \
    --out build/animatic_v06_silent.mp4
# Sem hardware: --preset veryfast --crf 25 (muito mais rápido que slow).
ffmpeg -y -i build/animatic_v06_silent.mp4 -i build/audio/final_neural.wav \
    -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest \
    deliver/inercia/termollm_1080p25.mp4
```

A taxa de cada frase é tentada por ordem `+0%, -4%, -8%, -12%, -16%, -20%`: escolhe-se a primeira que caiba no intervalo do guião. As 40 frases couberam a `+0%`, com 126,6 s de fala em 298 s, sem sobreposições e última frase a terminar em 296,64 s (com `OFFSET`). O render final: 298,0 s, 1920×1080@25, H.264 VAAPI QP 25 / AAC 192 kb/s estéreo 48 kHz, 34,6 MiB, −15,9 LUFS / −1,5 dBTP. A variante rule-based usa o mesmo vídeo silencioso com `build/audio/final.wav` e o `timing.json` por omissão.

## Revisão v6.1 (28 nov. 2026)

- `synthesize()` já não usa `silenceremove` do ffmpeg: o silêncio é recortado em Python por envelope RMS (20 ms, −45 dB, 50 ms de silêncio garantidos em cada extremo), para não cortar consoantes finais. Fala real: 126,6 s; as 40 linhas terminam com os últimos 30 ms a −240 dB.
- `recap_card` usa largura 1500 px (linha 2 sem quebra); barra de S43 centrada em `W//2`; barra do título com alpha dependente de `a`; S20 sem `spec`.
- Crop de Clausius alargado em S29 e `draw_arrow`; `highlight` cobre as duas leis. Joule e Clapeyron regenerados/cortados; inset2 de S11 passa a 150 px.
- 140 verificações de congruência, 0 falhas (inclui cauda < −55 dB e soma das durações).

## Revisão v6 (28 nov. 2026)

- Sistema editorial: `#F4F1EA` / `#171717` / `#6C6860` / `#D04A2B`, Space Grotesk + Inter; sem moldura, cabeça corrente, marcas `EST.`/`FACS.`/`FIG.`/`Q.` nem assinaturas. Uma legenda de duas linhas e um crédito de rodapé por plano.
- Função única `transition_frame(prev, cur, a, kind)` usada por `transition_at` no render e nos stills: `wipe` em S16/S22/S28, `scale` em S20/S36/S39, `blur` em S32; `paper` nos cartões de capítulo e `cut` em S00/S27.
- Voz Duarte com processamento limpo; L09 e L13 reformuladas; 327 palavras; 140 verificações, 0 falhas.

## Substituições sem reeditar a imagem

- **Voz humana:** gravar `build/audio/lines/L01.wav` … `L40.wav` com os tempos de `build/audio/timing.json`; correr `build/audio.py` sem `--force` não apaga os ficheiros existentes; depois `render.py`.
- **Logótipo da UC:** nenhum é usado. Se for acrescentado, é um único plano em `timeline.py` e não altera tempos.
- **Imagens:** trocar o ficheiro em `assets/raw/` mantendo o nome; a duotonização neutra é aplicada automaticamente. No v3 foram substituídos 9 ficheiros — ver `research/asset_upgrade_v3.md` — e os originais v2 foram preservados apenas até à limpeza v6.2; as versões antigas não estão mais no repositório.
- **Recortes de fac-símiles:** o campo `crop` em `timeline.py` usa fracções 0–1 e não destrói o original.
- **Tempos:** editar `timeline.py`; as entradas da narração vêm do guião e são deslocadas por `OFFSET`.

## Notas de conformidade

- Imagens e animações: nenhum modelo generativo é usado em nenhuma fase do build.
- A variante principal usa edge-tts; **termos de uso e regra «sem genAI» da Mostra Wild por confirmar** (`QA.md`). Para submissão estrita, usar a variante espeak-ng.
- Shaders programáticos: relógio 3 s, curva P–V ~4 s, partículas 6 s = 13 s (limite: 20 s).
- A paleta é aplicada por duotonização neutra (`#1A1816` / `#F6F2EA` / `#867E74`) com um único acento (`#D04A2B`).
- Facto vs especulação: `spec=True` desenha o losango `◇` e usa itálico.
- Fundo quase liso com grão fino (±1,5) e gradiente vertical de 1 %; sem luz móvel nem vinheta de fundo.
