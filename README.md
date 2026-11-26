# TermoLLM — *Falta o Carnot desta máquina*

Vídeo-ensaio de 4:58 em português europeu, para a **Inércia 2026** (tema: TEMPO) e para a UC **Termodinâmica e Teoria Cinética** (FCUL/LEBB).

**Tese:** o percurso histórico que vai das máquinas reais de Carnot pai à abstracção de Sadi, às leis de Kelvin e Clausius e à dissipação cósmica; e a pergunta, em aberto, se as máquinas que pensam terão um limite igualmente universal.

## Estado

**Refazimento v3 (26 nov. 2026) — renderizado e revisto.** Guião de 317 palavras, montagem de 44 planos, 4:58 a 1080p25, áudio estéreo a −16 LUFS, 62 MB. Nove assets foram substituídos por fontes primárias e a composição foi revista; `build/check_congruence.py` tem 92 verificações, todas OK. O vídeo em `deliver/inercia/termollm_1080p25.mp4` usa a voz principal `pt-PT-RaquelNeural` (edge-tts); a reserva rule-based com espeak-ng está em `build/animatic_v03_espeak.mp4`. **Os termos da voz neural e a conformidade com a regra «sem genAI» da Mostra Wild precisam de confirmação — ver `QA.md`.**

## Estrutura

```
research/          fichas de pessoas, documentos, autómatos, info-física, materiais, regras da Inércia
assets/
  raw/             imagens originais descarregadas
  raw/_previous_v2/  originais v2 preservados (v3)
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

- Abrir `QA.md` (secção «v3 — assets e composição») e `research/00_metodo.md`.
- Ver `research/asset_upgrade_v3.md` para os 9 assets substituídos, fontes, licenças e riscos de crop.
- Ver `assets/ATTRIBUTION.csv` para todas as licenças.
- As citações originais estão em `research/02_documentos.md`, com tradução PT-PT nossa.
- Correr `python3 build/check_congruence.py` (92 verificações, 0 falhas).

## Comando de render

```bash
python3 build/render.py
```

Saída: `build/animatic_v04.mp4` (1920×1080, 25 fps, 4:58, H.264/AAC). O comando chama `build/audio.py` e só regenera a voz se as definições mudarem; depois compõe os 7450 quadros e codifica com ffmpeg.

Testes rápidos:

```bash
python3 build/render.py --seconds 12 --no-audio
python3 build/render.py --stills 4.5,15,52,105,194,230,272
```

## Nota de conformidade

A Inércia 2026 não permite genAI fora da Mostra de genAI. Decisão original (CHECKPOINT 1): **Mostra Wild**, narração com espeak-ng (síntese de formantes por regras). Em v0.5, a pedido do realizador, a variante principal passou a usar `pt-PT-RaquelNeural` (edge-tts) por soar menos robótica; a variante rule-based continua disponível. **Termos de uso e conformidade não confirmados:** ver `QA.md` antes de submeter. Licença do vídeo: **CC BY-SA 4.0** (por causa da fotografia CC BY-SA do Escritor de Jaquet-Droz). Ver `research/06_inercia.md`.

O áudio é estéreo, normalizado a −16 LUFS e −1,5 dBTP; a narração é deliberadamente esparsa (176,1 s de fala em 298 s na variante neural; 176,6 s na variante espeak-ng), com pausas preenchidas por um leito sintético determinístico.
