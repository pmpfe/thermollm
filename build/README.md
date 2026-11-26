# Build — como renderizar

## Comando único

```bash
python3 build/render.py --config build/config.yaml
```

Gera `build/animatic_v0.mp4`: 1920×1080, 25 fps, 294,0 s (4:54), H.264/AAC, áudio ≈ −14,5 LUFS.

O comando chama automaticamente `build/make_audio.py`, que:
1. lê `build/audio/narration_preview.wav` (40 frases espeak-ng, geradas por `script/make_voice.py`);
2. soma um drone de síntese aditiva determinística (`ambient.wav`);
3. escreve `mixed.wav` e `final.wav` (48 kHz, normalizado).

## Ficheiros

| Ficheiro | Função |
|---|---|
| `config.yaml` | planos, tempos, assets, paleta, tipografia, parâmetros de vídeo |
| `render.py` | composição quadro a quadro (PIL/NumPy) + ffmpeg |
| `make_audio.py` | som ambiente, mistura e normalização |
| `make_voice.py` (em `script/`) | narração frase a frase a partir de `script/GUIAO.md` |
| `contact.py` | folhas de contacto de 30 s em `build/review/` |
| `audio/timing.json` | ID, entrada, duração e texto de cada frase |

## Testes e revisão

```bash
python3 build/render.py --config build/config.yaml --seconds 12 --no-audio   # teste rápido
python3 build/render.py --config build/config.yaml --start 87 --seconds 2 --no-audio
python3 build/contact.py --video build/animatic_v0.mp4                        # 10 folhas de 30 s
```

## Substituições sem reeditar a imagem

- **Voz humana:** gravar `build/audio/lines/L01.wav` … `L40.wav` com os tempos de `build/audio/timing.json`; voltar a correr `make_voice.py` **sem** `--force` não apaga os ficheiros existentes; depois `render.py`.
- **Logótipo da UC:** nenhum é usado. Se for acrescentado, é um único plano (`S44` no config) e não altera tempos.
- **Imagens:** trocar o ficheiro em `assets/raw/` mantendo o nome; a duotonização sépia é aplicada automaticamente.
- **Recortes de fac-símiles:** o campo `crop: [x0,y0,x1,y1]` em `config.yaml` usa fracções 0–1 e não destrói o original.

## Notas de conformidade

- Nenhum modelo generativo é usado em nenhuma fase do build.
- Shaders programáticos: relógio 3 s, curva P–V 4 s, partículas 6 s = 13 s (limite: 20 s).
- A paleta é aplicada por duotonização: marfim, sépia, tinta e um único acento (`#9C3B2E`).
- Facto vs especulação: `spec: true` no config desenha o losango `◇` e usa itálico.
