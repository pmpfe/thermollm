# A Seta do Tempo e a Limite da Energia / Conquistar o tempo

Ensaio audiovisual e repositório de investigação histórica e científica em torno da termodinâmica, da informação e dos modelos de linguagem (*Thermodynamics & LLMs*), desenvolvido em **Skia GPU + SkSL shaders** (1920×1080, 25 fps, PT-PT).

## Estado atual

- **Entrega mais recente (v7 — *O Limite e a Seta*):** [`deliver/v7/termollm_v7_1080p25.mp4`](deliver/v7/termollm_v7_1080p25.mp4) (240 s, H.264/AAC, `-16.0 LUFS`). Ficha técnica em [`deliver/v7/info.txt`](deliver/v7/info.txt).
- **Motor v7:** [`build/v7/`](build/v7/) (`script_v7.py`, `shaders_v7.py`, `scenes_v7.py`, `render_v7.py`, `audio_v7.py`, `audio/timing.json`), usando o wrapper EGL/CPU [`build/perf/skia_gpu.py`](build/perf/skia_gpu.py).
- **Preparação v8 (*Conquistar o tempo*):** 30 novos *assets* históricos/científicos em [`assets/raw/v8/`](assets/raw/v8/) catalogados em [`assets/ATTRIBUTION_v8.csv`](assets/ATTRIBUTION_v8.csv) e snapshot do guião/plano por cena em [`research/conquistar_o_tempo_v8.md`](research/conquistar_o_tempo_v8.md).

## Estrutura principal

```
assets/
  raw/                     # Imagens históricas e primárias base (v6/v7)
  raw/v8/                  # 30 novas imagens PD/CC para "Conquistar o tempo" (v8)
  derived/                 # Recortes de fontes primárias
  licenses/                # Metadados de proveniência
  ATTRIBUTION.csv          # Registo v6/v7
  ATTRIBUTION_v8.csv       # Registo v8
build/
  fonts/                   # EB Garamond, Inter, Space Grotesk
  perf/skia_gpu.py         # Superfície Skia GPU (EGL) com fallback CPU
  v7/                      # Código de renderização Skia/SkSL e temporização da v7
deliver/
  v7/                      # Vídeo final v7 (termollm_v7_1080p25.mp4) + info.txt
  uc/                      # Conto e PDF para UC
demo/                      # Guiões YAML guardados como referência
research/                  # Investigação histórica/científica e snapshot v8
script/                    # Guião e storyboard base
QA.md                      # Verificação factual de datas, citações e leis físicas
```

## Reproduzir / renderizar a v7 noutro ambiente

1. Criar o ambiente virtual em `build/perf/.venv` (Python >= 3.12) e instalar dependências:
   ```bash
   python3 -m venv build/perf/.venv
   build/perf/.venv/bin/pip install -r build/v7/requirements.txt
   ```
2. Garantir `ffmpeg` no sistema (`libx264` em CPU ou `h264_vaapi` com `--hw` em GPU Intel/VAAPI).
3. Testar fotogramas (*stills*) em `build/v7/review/` ou renderizar o vídeo:
   ```bash
   build/perf/.venv/bin/python build/v7/render_v7.py --stills 1.5,37.0
   build/perf/.venv/bin/python build/v7/render_v7.py --hw   # ou sem --hw em CPU/libx264
   ```
   *(Para reconstruir `audio/final.wav` caso pretenda voltar a usar narração: requer `edge-tts>=7.3.1` ou `espeak-ng` e `build/v7/audio_v7.py`.)*

## Demo v8 (*Conquistar o tempo*) — Submissão Inércia 2026 (`GenAI`) & Tempo Real (Skia GPU + áudio)

Versão principal em tempo real (**Skia + OpenGL/EGL 60 fps**, `443,5 s` = `7m 23,5s`) em [`build/v8/demo_v8.py`](build/v8/demo_v8.py) com banda sonora eletrónica procedimental estilo *demoscene* (`sounddevice`) em [`build/v8/audio_v8.py`](build/v8/audio_v8.py) e ficha descritiva de submissão em [`deliver/inercia/info.txt`](deliver/inercia/info.txt).

**Procedimento simplificado — Linux / Windows** ([`COMO_CORRER.txt`](COMO_CORRER.txt)):
```bash
./run_demo.sh                  # Linux (ou `run_demo.bat` no Windows / `python run_demo.py`)
./run_demo.sh --fullscreen     # ecrã inteiro em tempo real
./run_demo.sh --no-audio       # sem som
./run_demo.sh --render         # gera MP4 1080p30 em CPU libx264 (ou --render --hw em Linux VAAPI)
```

**Atalhos na janela:** `Espaço` (pausa/play), `M` (silenciar/ativar áudio), `←/→` (±5 s), `↑/↓` ou `P/N` (mudar de cena 1–21), `[/]` (velocidade `0.5x–4x`), `H` (ocultar/mostrar HUD), `F` (ecrã inteiro), `R` (reiniciar), `Esc/Q` (sair).
