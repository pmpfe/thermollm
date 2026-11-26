# TermoLLM — *Falta o Carnot desta máquina*

Vídeo-ensaio de 4:58 em português europeu, para a **Inércia 2026** (tema: TEMPO) e para a UC **Termodinâmica e Teoria Cinética** (FCUL/LEBB).

**Tese:** o percurso histórico que vai das máquinas reais de Carnot pai à abstracção de Sadi, às leis de Kelvin e Clausius e à dissipação cósmica; e a pergunta, em aberto, se as máquinas que pensam terão um limite igualmente universal.

## Estado

**Fase 4 concluída — versão de entrega.** Guião de 314 palavras, montagem de 44 planos, narração espeak-ng, áudio estéreo a −16 LUFS, 1080p25. O filme está em `build/animatic_v04.mp4` e a cópia de entrega em `deliver/inercia/termollm_1080p25.mp4`.

## Estrutura

```
research/          fichas de pessoas, documentos, autómatos, info-física, materiais, regras da Inércia
assets/
  raw/             imagens originais descarregadas
  derived/         recortes de fac-símiles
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
deliver/
  inercia/         vídeo + info.txt
  uc/              CONTO.md + CONTO.pdf
```

## Verificação rápida

- Abrir `QA.md` e `research/00_metodo.md`.
- Ver `assets/ATTRIBUTION.csv` para todas as licenças.
- As citações originais estão em `research/02_documentos.md`, com tradução PT-PT nossa.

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

A Inércia 2026 não permite genAI fora da Mostra de genAI. Decisão: **Mostra Wild**, narração com espeak-ng (síntese de formantes por regras), sem modelos generativos. Vozes neurais ficaram apenas como amostras em `script/voice_samples/`. Licença do vídeo: **CC BY-SA 4.0** (por causa da fotografia CC BY-SA do Escritor de Jaquet-Droz). Ver `research/06_inercia.md`.

O áudio é estéreo, normalizado a −16 LUFS e −1,5 dBTP; a narração é deliberadamente esparsa (174,7 s de fala em 298 s), com pausas preenchidas por um leito sintético determinístico.
