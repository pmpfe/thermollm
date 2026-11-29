# TermoLLM — *Falta o Carnot da máquina que pensa*

Vídeo-ensaio de 4:58 em português europeu, para a **Inércia 2026** (tema: TEMPO) e para a UC **Termodinâmica e Teoria Cinética** (FCUL/LEBB).

**Tese:** o percurso histórico que vai das máquinas reais de Carnot pai à abstracção de Sadi, às leis de Kelvin e Clausius e à dissipação cósmica; e a pergunta, em aberto, se as máquinas que pensam terão um limite igualmente universal.

## Estado

**v6.1 (28 nov. 2026) — editorial moderno, voz com cauda corrigida e fac-símiles completos.** Guião de 327 palavras, 44 planos, 298,0 s a 1080p25, H.264/AAC estéreo 34,6 MiB, −15,9 LUFS / −1,5 dBTP. Sistema visual editorial (fundo `#F4F1EA`, Space Grotesk + Inter, recortes vintage apenas como conteúdo), sem moldura, cabeça corrente, marcas FIG./EST. nem assinaturas; uma legenda de duas linhas e um crédito por plano. Voz entregue: `pt-PT-DuarteNeural` (edge-tts 7.3.1, 40 frases a `+0%`, 126,6 s de fala, sem sobreposições); reserva espeak-ng com 179,5 s. Transições `cut`/`paper`/`wipe`/`scale`/`blur` numa função única. `build/check_congruence.py`: 140 verificações, 0 falhas. Em v6.1 o corte de silêncio da voz passou a ser feito por envelope RMS em Python (sem truncar consoantes finais) e os fac-símiles de Joule/Clapeyron e o inset de S11 foram refeitos sem linhas cortadas. **Os termos da voz neural e a conformidade com a regra «sem genAI» da Mostra Wild precisam de confirmação — ver `QA.md`.**

## Estrutura

```
research/          fichas de pessoas, documentos, autómatos, info-física, materiais, regras da Inércia
assets/
  raw/             imagens originais descarregadas
  raw/_source_primary/  páginas originais dos fac-símiles v5 (IA, domínio público)
  derived/         recortes de fac-símiles
  licenses/        metadados JSON (Commons)
  ATTRIBUTION.csv  autor, licença, URL, data de acesso (fonte de verdade)
QA.md              afirmações factuais, fontes e estado
CHANGELOG.md       o que mudou e porquê
script/            GUIAO.md, STORYBOARD.md, make_voice.py, voice_samples/
build/
  timeline.py      fonte única da montagem (planos, cenas, OFFSET, TOTAL)
  render.py        composição quadro a quadro + ffmpeg
  audio.py         narração, reverberação, ambiente, mistura e normalização
  fonts/           Space Grotesk + Inter (OFL)
  audio/           frases L01–L40, timing.json, final.wav
  review/          fotogramas e folhas de contacto
deliver/
  inercia/         vídeo + info.txt
  uc/              CONTO.md + CONTO.pdf
```

Na limpeza v6.2 foram removidos os arquivos locais (`assets/raw/_previous_v2/`,
`assets/derived/_previous_v2/`, `assets/raw/_rejected/` e `build/video_archive/`)
e os ficheiros obsoletos `build/config.yaml`, `build/make_audio.py` e
`build/verify.py`. Os originais de proveniência em `assets/raw/_source_primary/`
(juntamente com `assets/raw/` e `assets/derived/`) e a atribuição em
`assets/ATTRIBUTION.csv` continuam a ser a fonte de verdade. O histórico completo
desses ficheiros permanece em `CHANGELOG.md`.

## Verificação rápida

- Abrir `QA.md` (secção «v6 — editorial moderno e voz natural» e histórico v5/v4/v3) e `research/00_metodo.md`.
- Ver `research/asset_upgrade_v3.md` para os 9 assets substituídos, fontes, licenças e riscos de crop.
- Ver `assets/ATTRIBUTION.csv` para todas as licenças.
- As citações originais e as novas fontes primárias estão em `research/02_documentos.md` e na secção v5 de `QA.md`, com tradução PT-PT nossa.
- Correr `python3 build/check_congruence.py` (140 verificações, 0 falhas).
- Correr `python3 build/perf_demo/check_repo_clean.py` para confirmar, sem renders,
  que os arquivos limpos não voltaram e que todos os assets e atribuições existem.

## Comandos de render e voz

```bash
python3 build/audio.py --force                 # actualiza timing.json e a voz rule-based
PYTHONPATH=/tmp/opencode/edge_new python3 build/voice_neural.py --force --voice pt-PT-DuarteNeural  # voz entregue
python3 build/check_congruence.py
python3 build/render.py --no-audio --hw --crf 25 \
    --timing build/audio/timing_neural.json \
    --out build/animatic_v06_silent.mp4
ffmpeg -y -i build/animatic_v06_silent.mp4 -i build/audio/final_neural.wav \
    -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest \
    deliver/inercia/termollm_1080p25.mp4
```

Saída: 1920×1080, 25 fps, 4:58, H.264/AAC. Sem `--timing`, `render.py` lê
`build/audio/timing.json` (voz rule-based) — comportamento por omissão inalterado.
Se VAAPI não estiver disponível, usar `--preset veryfast --crf 25`.

Testes rápidos:

```bash
python3 build/render.py --seconds 12 --no-audio
python3 build/render.py --stills 38.0,51.0,63.0,116.5,123.5,250.5,296.5 \
    --no-audio --timing build/audio/timing_neural.json
```

## Nota de conformidade

A Inércia 2026 não permite genAI fora da Mostra de genAI. Decisão original (CHECKPOINT 1): **Mostra Wild**, narração com espeak-ng (síntese de formantes por regras). Em v0.5, a pedido do realizador, a variante principal passou a usar edge-tts; em v6, também a pedido do realizador, a voz entregue é `pt-PT-DuarteNeural` com ritmo natural; a variante rule-based continua disponível. **Termos de uso e conformidade não confirmados:** ver `QA.md` antes de submeter. Licença do vídeo: **CC BY-SA 4.0** (por causa da fotografia CC BY-SA do Escritor de Jaquet-Droz). Ver `research/06_inercia.md`.

O áudio é estéreo, normalizado a −16 LUFS e −1,5 dBTP; a narração é deliberadamente esparsa (126,6 s de fala em 298 s na variante Duarte; 179,5 s na variante espeak-ng), com pausas preenchidas por um leito sintético determinístico.
