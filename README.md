# TermoLLM — *Falta o Carnot desta máquina*

Vídeo-ensaio de ≤ 5:00 em português europeu, para a **Inércia 2026** (tema: TEMPO) e para a UC **Termodinâmica e Teoria Cinética** (FCUL/LEBB).

**Tese:** o percurso histórico que vai das máquinas reais de Carnot pai à abstracção de Sadi, às leis de Kelvin e Clausius e à dissipação cósmica; e a pergunta, em aberto, se as máquinas que pensam terão um limite igualmente universal.

## Estado

**Fase 2 concluída — CHECKPOINT 2.** Pesquisa, materiais, guião de 314 palavras, storyboard e narração em espeak-ng (`build/audio/narration_preview.wav`). Ainda não há render de imagem.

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
build/audio/       frases L01–L40, timing.json, narration_preview.wav
build/             (Fase 3–4) pipeline reproduzível
deliver/
  inercia/         (Fase 5) vídeo + info.txt
  uc/              (Fase 5) conto PDF + logótipo
```

## Verificação rápida

- Abrir `QA.md` e `research/00_metodo.md`.
- Ver `assets/ATTRIBUTION.csv` para todas as licenças.
- As citações originais estão em `research/02_documentos.md`, com tradução PT-PT nossa.

## Comando de render (a implementar na Fase 3)

```bash
python3 build/render.py --config build/config.yaml
```

Saída prevista: `deliver/inercia/termollm_1080p25.mp4`, H.264, 25 fps, áudio normalizado a −14 LUFS.

## Nota de conformidade

A Inércia 2026 não permite genAI fora da Mostra de genAI. Decisão: **Mostra Wild**, narração com espeak-ng (síntese de formantes por regras), sem modelos generativos. Vozes neurais ficaram apenas como amostras em `script/voice_samples/`. Licença do vídeo: **CC BY-SA 4.0**. Ver `research/06_inercia.md`.
