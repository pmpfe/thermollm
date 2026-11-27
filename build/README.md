# Build — como renderizar

## Comando único

```bash
python3 build/render.py
```

Gera `build/animatic_v04.mp4`: 1920×1080, 25 fps, 298,0 s (4:58), H.264/AAC, áudio estéreo a −16 LUFS / −1,5 dBTP (variante espeak-ng). A variante com voz neural usa os comandos abaixo, com `--timing build/audio/timing_neural.json`. Em v5 o guião tem 325 palavras e as verificações de congruência são 128.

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
| `voice_neural.py` | voz edge-tts da variante principal (texto sempre do guião, sem `TTS_TEXT`) |
| `make_conto_pdf.py` | compõe `deliver/uc/CONTO.pdf` a partir de `CONTO.md` |
| `fonts/` | EB Garamond + Inter, com licenças OFL |
| `contact.py` | folhas de contacto de 30 s em `build/review/` |
| `check_congruence.py` | cruza guião, tempos, planos, assets e atribuição; 128 verificações (v5) |
| `audio/timing.json` | ID, entrada relativa, duração, texto e colocação absoluta de cada frase (espeak-ng) |
| `audio/timing_neural.json` | mesmos campos para a voz neural entregue; lido com `--timing` |
| `config.yaml` | **obsoleto** (animático v0); mantido apenas como registo histórico |
| `make_audio.py` | **obsoleto**; substituído por `audio.py` |

## Testes e revisão

```bash
python3 build/render.py --seconds 12 --no-audio                 # teste rápido
python3 build/render.py --start 87 --seconds 2 --no-audio
python3 build/render.py --stills 38.0,51.0,63.0,85.0,116.5,123.5,169.5,183.0,250.5,269.5,296.5 \
    --no-audio --timing build/audio/timing_neural.json            # fotogramas v5
python3 build/contact.py --video build/animatic_v04.mp4         # folhas de 30 s
python3 build/check_congruence.py                               # guião ↔ imagem ↔ áudio
```

## Refazimento v3 (26 nov. 2026)

- Nove assets substituídos por fontes primárias e composição revista (revelação de moldura, deriva de etiquetas, numeração `EST.`/`FACS.`/`FIG.`/`Q.xx`, `safe_bottom()`, realce nos fac-símiles, espinha tipográfica nos cartões). Fontes, licenças e riscos de crop em `research/asset_upgrade_v3.md`.
- Originais v2 preservados em `assets/raw/_previous_v2/` e `assets/derived/_previous_v2/`. Os vídeos anteriores ficam em `build/video_archive/` (local, não versionado).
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
python3 build/voice_neural.py --voice pt-PT-RaquelNeural --force
# Codificação por hardware (VAAPI, disponível nesta máquina):
python3 build/render.py --no-audio --hw --crf 25 \
    --timing build/audio/timing_neural.json \
    --out build/animatic_v05_silent.mp4
# Sem hardware: --preset veryfast --crf 25 (muito mais rápido que slow).
ffmpeg -y -i build/animatic_v05_silent.mp4 -i build/audio/final_neural.wav \
    -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest \
    deliver/inercia/termollm_1080p25.mp4
```

A taxa de cada frase é escolhida de −42 % a −18 %, a mais lenta que caiba no
intervalo do guião; a linha temporal não muda e as legendas vêm do `timing`
da voz entregue. Foram 176,7 s de fala em 298 s, sem sobreposições e com a
última frase a terminar dentro de 298 s. O render final foi medido em 298,0 s,
1920×1080@25, H.264 VAAPI QP 25 / AAC 192 kb/s estéreo, 61,8 MiB, −15,8 LUFS /
−1,9 dBTP. A variante rule-based usa o mesmo vídeo silencioso com
`build/audio/final.wav` e o `timing.json` por omissão.

## Substituições sem reeditar a imagem

- **Voz humana:** gravar `build/audio/lines/L01.wav` … `L40.wav` com os tempos de `build/audio/timing.json`; correr `build/audio.py` sem `--force` não apaga os ficheiros existentes; depois `render.py`.
- **Logótipo da UC:** nenhum é usado. Se for acrescentado, é um único plano em `timeline.py` e não altera tempos.
- **Imagens:** trocar o ficheiro em `assets/raw/` mantendo o nome; a duotonização sépia é aplicada automaticamente. No v3 foram substituídos 9 ficheiros — ver `research/asset_upgrade_v3.md` — e os originais v2 ficam em `assets/*/_previous_v2/`.
- **Recortes de fac-símiles:** o campo `crop` em `timeline.py` usa fracções 0–1 e não destrói o original.
- **Tempos:** editar `timeline.py`; as entradas da narração vêm do guião e são deslocadas por `OFFSET`.

## Notas de conformidade

- Imagens e animações: nenhum modelo generativo é usado em nenhuma fase do build.
- A variante principal usa edge-tts; **termos de uso e regra «sem genAI» da Mostra Wild por confirmar** (`QA.md`). Para submissão estrita, usar a variante espeak-ng.
- Shaders programáticos: relógio 3 s, curva P–V ~4 s, partículas 6 s = 13 s (limite: 20 s).
- A paleta é aplicada por duotonização: marfim, sépia, tinta e um único acento (`#9C3B2E`).
- Facto vs especulação: `spec=True` desenha o losango `◇` e usa itálico.
- Grão fino e quase estático; a textura do papel já fornece o detalhe e o bitrate mantém-se controlado.
