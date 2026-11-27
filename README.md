# TermoLLM — *Falta o Carnot da máquina que pensa*

Vídeo-ensaio de 4:58 em português europeu, para a **Inércia 2026** (tema: TEMPO) e para a UC **Termodinâmica e Teoria Cinética** (FCUL/LEBB).

**Tese:** o percurso histórico que vai das máquinas reais de Carnot pai à abstracção de Sadi, às leis de Kelvin e Clausius e à dissipação cósmica; e a pergunta, em aberto, se as máquinas que pensam terão um limite igualmente universal.

## Estado

**v5 (26 nov. 2026) — fontes primárias e legibilidade.** Guião de 325 palavras, montagem de 44 planos, 4:58 a 1080p25, H.264/AAC estéreo (61,8 MiB, −15,8 LUFS / −1,9 dBTP). A voz neural continua a ser a principal (`pt-PT-RaquelNeural`, edge-tts 7.3.1; 176,7 s de fala, sem sobreposições); a reserva rule-based com espeak-ng tem 178,4 s. `build/check_congruence.py` tem 128 verificações, todas OK. Sem letras riscadas, citações primárias para todos os autores com citação aplicável, folha de 1803 inteira, recap reformulado em termos de limites e possibilidades. **Os termos da voz neural e a conformidade com a regra «sem genAI» da Mostra Wild precisam de confirmação — ver `QA.md`.**

## Estrutura

```
research/          fichas de pessoas, documentos, autómatos, info-física, materiais, regras da Inércia
assets/
  raw/             imagens originais descarregadas
  raw/_previous_v2/  originais v2 preservados (v3)
  raw/_source_primary/  páginas originais dos fac-símiles v5 (IA, domínio público)
  derived/         recortes de fac-símiles
  derived/_previous_v2/  recortes v2 preservados (v3)
  licenses/        metadados JSON (Commons)
  ATTRIBUTION.csv  autor, licença, URL, data de acesso
QA.md              afirmações factuais, fontes e estado
CHANGELOG.md       o que mudou e porquê
script/            GUIAO.md, STORYBOARD.md, make_voice.py, voice_samples/
build/
  timeline.py      fonte única da montagem (planos, cenas, OFFSET, TOTAL)
  render.py        composição quadro a quadro + ffmpeg
  audio.py         narração, reverberação, ambiente, mistura e normalização
  fonts/           EB Garamond + Inter (OFL)
  audio/           frases L01–L40, timing.json, final.wav
  review/          fotogramas e folhas de contacto
  video_archive/   vídeos anteriores (local, não versionado)
deliver/
  inercia/         vídeo + info.txt
  uc/              CONTO.md + CONTO.pdf
```

## Verificação rápida

- Abrir `QA.md` (secções «v5 — fontes primárias e legibilidade», «v4 — clareza e redundância» e «v3 — assets e composição») e `research/00_metodo.md`.
- Ver `research/asset_upgrade_v3.md` para os 9 assets substituídos, fontes, licenças e riscos de crop.
- Ver `assets/ATTRIBUTION.csv` para todas as licenças.
- As citações originais e as novas fontes primárias estão em `research/02_documentos.md` e na secção v5 de `QA.md`, com tradução PT-PT nossa.
- Correr `python3 build/check_congruence.py` (128 verificações, 0 falhas).

## Comandos de render e voz

```bash
python3 build/audio.py --force                 # actualiza timing.json e a voz rule-based
python3 build/voice_neural.py --force          # edge-tts RaquelNeural (voz principal)
python3 build/check_congruence.py
python3 build/render.py --no-audio --hw --crf 25 \
    --timing build/audio/timing_neural.json \
    --out build/animatic_v05_silent.mp4
ffmpeg -y -i build/animatic_v05_silent.mp4 -i build/audio/final_neural.wav \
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

A Inércia 2026 não permite genAI fora da Mostra de genAI. Decisão original (CHECKPOINT 1): **Mostra Wild**, narração com espeak-ng (síntese de formantes por regras). Em v0.5, a pedido do realizador, a variante principal passou a usar `pt-PT-RaquelNeural` (edge-tts) por soar menos robótica; a variante rule-based continua disponível. **Termos de uso e conformidade não confirmados:** ver `QA.md` antes de submeter. Licença do vídeo: **CC BY-SA 4.0** (por causa da fotografia CC BY-SA do Escritor de Jaquet-Droz). Ver `research/06_inercia.md`.

O áudio é estéreo, normalizado a −16 LUFS e −1,5 dBTP; a narração é deliberadamente esparsa (176,7 s de fala em 298 s na variante neural; 178,4 s na variante espeak-ng), com pausas preenchidas por um leito sintético determinístico.
