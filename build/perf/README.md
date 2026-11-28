# `build/perf/` — preparação de performance

Ficheiros de medição **isolados** do render entregue. Nenhum destes scripts
altera `render.py`, `timeline.py`, `demo.py`, assets, legendas ou MP4.

| ficheiro | função |
|---|---|
| `PERF_PLAN.md` | estado actual, ranking de optimizações, decisão e números medidos |
| `skia_gpu.py` | superfície Skia headless: EGL/OpenGL com fallback raster CPU |
| `bench_skia.py` | micro-benchmarks PIL/NumPy vs Skia CPU vs Skia GPU |
| `profile_render.py` | `cProfile` de 5 s de composição, sem gravar vídeo |
| `.venv/` | ambiente local com `skia-python==144.1` (**não versionar**) |

## Instalação

O Python do sistema já traz `numpy`, `Pillow` e `PyYAML`, mas não traz `skia`.
Cria um venv com acesso aos pacotes do sistema e instala apenas o wheel Skia:

```bash
python3 -m venv --system-site-packages build/perf/.venv
build/perf/.venv/bin/python -m pip install skia-python==144.1
build/perf/.venv/bin/python -c "import skia; print(skia.__version__)"   # 144.1
```

O venv é local e não deve entrar no git. **Não editei o `.gitignore` principal**
(está fora do isolamento desta tarefa); ao integrar, acrescente a linha:

```
build/perf/.venv/
```

Requisitos já presentes na máquina: Mesa com EGL surfaceless,
`libEGL.so.1`, OpenGL 4.6 core, GPU Intel UHD (8086:9b41). Sem EGL, o helper
cai para CPU e `alvo.backend == "cpu"` — não é erro.

## Como correr

```bash
# Micro-benchmarks (6 operações × 3 variantes; alguns segundos)
build/perf/.venv/bin/python build/perf/bench_skia.py --reps 10 --warmup 3

# Só CPU, quando se quer comparar sem EGL
build/perf/.venv/bin/python build/perf/bench_skia.py --no-gpu

# Perfil de 5 s de composição (125 quadros), sem MP4
build/perf/.venv/bin/python build/perf/profile_render.py --seconds 5 --top 5
```

`bench_skia.py` importa `build/render.py` apenas para extrair as funções reais
(`Cover.frame`, `draw_tracked`, `text_layer`, `make_grain`) e compara com
equivalentes Skia. **`render.py` não é modificado e `main()` não é chamado.**

### Como ler a tabela

* `PIL/NP` — baseline actual (ms por operação, mediana).
* `SkCPU` — Skia raster, **sem** readback.
* `CPU+read` / `GPU+read` — incluem `makeImageSnapshot().toarray()`, necessário
  para entregar RGBA ao encoder. É esta coluna que importa para a decisão.
* `GPU(subm)` — só submissão assíncrona (`dc.flush()` **não espera** a GPU);
  não é comparável com os tempos de CPU sem readback.
* `xGPU+read` — speedup do `PIL/NP` sobre `GPU+read`.

## Limitações

1. **GPU integrada e partilhada.** O mesmo chip UHD faz o desenho Skia e o
   encode VAAPI. Não foram medidas contenção nem renders completos — apenas
   medições curtas (≤ 10 iterações por operação, 125 quadros de perfilagem).
2. **Readback é um custo real.** 1920×1080 RGBA: ~3,7 ms na GPU, ~6,0 ms no
   raster Skia; o caminho actual `convert("RGB").tobytes()` custa ~4,4 ms.
   Em operações pequenas o readback anula a vantagem do desenho GPU.
3. **Contexto EGL é por thread.** `eglMakeCurrent` é thread-local: cria e usa
   cada `SkiaTarget` na mesma thread; para paralelismo, um contexto por worker.
4. **Fallback silencioso.** Se EGL/Skia falhar, `SkiaTarget` usa raster CPU.
   Confira sempre `alvo.backend` antes de acreditar nos números GPU.
5. **Caches do render.** `text_layer` e `Renderer.cover` são cacheados em
   produção. O benchmark do wrapping usa `text_layer.__wrapped__` (cache
   frio); o speedup reportado é o pior caso, não o custo por quadro real.
6. **Equivalência aproximada.** O `Cover.frame` faz LANCZOS para 1,22× e
   depois crop+bilinear; o equivalente Skia amostra a imagem original com
   filtro linear num único `drawImageRect`. Não são pixel-idênticos.
7. **Ruído.** As medições foram feitas com carga média 3,6–7 (outro executor
   activo). Valores de GPU+read variaram entre ~4,0 e ~6,7 ms entre execuções;
   use `--reps 30` com máquina livre para números estáveis.
8. **Fontconfig.** Skia imprime avisos `Fontconfig error/warning` no arranque;
   são do sistema, não afectam as medições (redireccione `stderr` se incomodar).
9. **Sem gravação.** `profile_render.py` descarta os frames; nenhum `.mp4` é
   criado, tocado ou apagado por estes scripts.
