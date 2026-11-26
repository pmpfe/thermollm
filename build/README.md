# Build — como renderizar

## Comando único

```bash
python3 build/render.py
```

Gera `build/animatic_v04.mp4`: 1920×1080, 25 fps, 298,0 s (4:58), H.264/AAC, áudio estéreo a −16 LUFS / −1,5 dBTP.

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
| `audio.py` | voz, reverberação, ambiente, mistura e normalização |
| `fonts/` | EB Garamond + Inter, com licenças OFL |
| `contact.py` | folhas de contacto de 30 s em `build/review/` |
| `audio/timing.json` | ID, entrada relativa, duração, texto e colocação absoluta de cada frase |
| `config.yaml` | **obsoleto** (animático v0); mantido apenas como registo histórico |
| `make_audio.py` | **obsoleto**; substituído por `audio.py` |

## Testes e revisão

```bash
python3 build/render.py --seconds 12 --no-audio                 # teste rápido
python3 build/render.py --start 87 --seconds 2 --no-audio
python3 build/render.py --stills 4.5,15,52,105,194,230,272      # fotogramas
python3 build/contact.py --video build/animatic_v04.mp4         # folhas de 30 s
```

## Substituições sem reeditar a imagem

- **Voz humana:** gravar `build/audio/lines/L01.wav` … `L40.wav` com os tempos de `build/audio/timing.json`; correr `build/audio.py` sem `--force` não apaga os ficheiros existentes; depois `render.py`.
- **Logótipo da UC:** nenhum é usado. Se for acrescentado, é um único plano em `timeline.py` e não altera tempos.
- **Imagens:** trocar o ficheiro em `assets/raw/` mantendo o nome; a duotonização sépia é aplicada automaticamente.
- **Recortes de fac-símiles:** o campo `crop` em `timeline.py` usa fracções 0–1 e não destrói o original.
- **Tempos:** editar `timeline.py`; as entradas da narração vêm do guião e são deslocadas por `OFFSET`.

## Notas de conformidade

- Nenhum modelo generativo é usado em nenhuma fase do build.
- Shaders programáticos: relógio 3 s, curva P–V ~4 s, partículas 6 s = 13 s (limite: 20 s).
- A paleta é aplicada por duotonização: marfim, sépia, tinta e um único acento (`#9C3B2E`).
- Facto vs especulação: `spec=True` desenha o losango `◇` e usa itálico.
- Grão fino e quase estático; a textura do papel já fornece o detalhe e o bitrate mantém-se controlado.
