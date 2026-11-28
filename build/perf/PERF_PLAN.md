# Plano de performance — preparação pós-v6.1

Documento de preparação. Nada aqui altera o render entregue (44 planos, 298,0 s,
OFFSET=3,0, IDS, guião, sistema visual ou MP4). Todos os números abaixo foram
medidos neste ambiente, excepto onde se diz explicitamente «não medido».

## Estado actual (medido)

* Render: PIL 13.0.0 + NumPy 2.5.5, 1920×1080 @ 25 fps, 7450 quadros,
  composição em Python e encode H.264 VAAPI (`/dev/dri/renderD128`).
* Paralelismo 1→4 workers: **31,6 fps no filme completo**, já documentado por
  outro executor em `build/README.md` (não re-medido aqui).
* Perfil de 5 s (125 quadros, t=3,0–8,0, `timing_neural.json`, sem gravar MP4):
  **54,4 ms/quadro** só de composição. Tempo total 6,80 s.
* Top 5 por tempo próprio (`cProfile`):

| # | função | s | % de 6,80 s |
|---|---|---:|---:|
| 1 | `PIL._imaging.alpha_composite` (754 chamadas) | 2,618 | 38,5 % |
| 2 | `ImagingCore.resize` (100) | 2,201 | 32,4 % |
| 3 | `ImagingCore.convert` (375) | 0,921 | 13,5 % |
| 4 | `PIL._imaging.blend` (40) | 0,349 | 5,1 % |
| 5 | `ImagingCore.crop` (754) | 0,282 | 4,1 % |

  Por tempo acumulado, `Renderer.compose` = 4,448 s (65 %) e
  `Cover.frame` (`render.py:245`) = 2,325 s (34 %): o Ken Burns é o maior
  alvo único. As cinco primitivas somam ~94 % do tempo de composição.

* Micro-benchmarks (mediana de 10 repetições, 3 de aquecimento, carga média
  ~3,6–7; ver `bench_skia.py`). O equivalente Skia do cover parte do mesmo
  `big` em 1,22× do `Cover`, para que o crop seja idêntico:

| operação | PIL/NP | Skia CPU | GPU (submissão) | GPU + readback | speedup vs PIL (GPU+read) |
|---|---:|---:|---:|---:|---:|
| cover+zoom 1920×1080 | 39,81 ms | 60,52 ms | 0,02 ms | 4,92 ms | **8,09×** |
| texto display 64 px | 1,62 ms | 0,10 ms | 0,06 ms | 4,97 ms | 0,33× (pior) |
| texto sans 26 px | 19,80 ms | 0,25 ms | 0,24 ms | 4,48 ms | 4,42× |
| 20 rects arredondados | 7,73 ms | 2,31 ms | 0,05 ms | 3,97 ms | 1,95× |
| legenda com wrapping * | 108,93 ms | 0,93 ms | 0,39 ms | 5,04 ms | 21,61× |
| grão full-frame | 14,50 ms | 6,36 ms | 0,03 ms | 4,22 ms | 3,44× |

  \* `text_layer.__wrapped__`: mede o custo **sem cache**. Em produção a
  função tem `@lru_cache`, portanto esse custo é pago uma vez por texto único,
  não por quadro. O speedup de 21,61× é o pior caso (cache frio).

* Readback isolado 1920×1080 RGBA: Skia CPU 6,03 ms, Skia GPU 3,65 ms,
  `np.asarray` de frame PIL 2,27 ms. Caminho de encode actual
  (`frame.convert("RGB").tobytes()`): **4,36 ms/quadro**. Ou seja: o readback
  mais a conversão custam mais do que todo o desenho GPU somado nas operações
  testadas.

## Ranking de optimizações

Ordenado por ganho esperado por custo/risco, não apenas por speedup bruto.

| # | Optimização | Ganho esperado | Risco | Custo de integração |
|---|---|---|---|---|
| 1 | **Paralelismo (já feito)** | 31,6 fps no filme completo (medido/outro executor) | Baixo (workers PIL+NumPy + concat) | Já integrado |
| 2 | **Cache de planos estáticos / frames** | Não medido. Eliminaria `compose` em planos sem movimento; o perfil mostra 65 % do tempo em `compose` e `resize` em 100 das 125 amostras | Baixo: reutiliza pixels já validados; atenção a transições e legendas animadas | Baixo: memoizar por `(shot id, quantised local time)` nos planos sem `motion` |
| 3 | **Skia GPU para operações full-frame (cover/Ken Burns, grão, rects)** | Medido por operação: 8,09× no cover, 3,44× no grão **incluindo readback**. Ganho end-to-end não medido | Médio: GPU UHD integrada partilhada com o encode VAAPI; contexto EGL é por-thread; pixels diferentes do LANCZOS+bilinear actual (risco visual) | Médio-alto: novo backend de composição + snapshot RGBA + QA visual |
| 4 | **Mover Ken Burns/transições para ffmpeg (`zoompan`, `xfade`)** | Não medido (não implementado). Atacaria directamente os 32 % de `resize` e 5 % de `blend` do perfil | Médio: qualidade/velocidade do `zoompan` diferentes; sincronização com legendas e áudio | Médio: reestruturar o pipeline em filtros; perde-se composição por quadro em Python |
| 5 | **Fontes / pré-render de texto** | Cold cache: PIL 108,93 ms vs Skia CPU 0,93 ms (legenda), 19,80 ms vs 0,25 ms (sans). Em produção já há `@lru_cache` + cache no `Renderer`, ganho real por quadro próximo de zero | Baixo: texto é determinístico e já cacheado | Baixo: aumentar/aquecer caches; pré-render de glyph runs só se houver texto novo por quadro |
| 6 | **Skia CPU (raster) em vez de GPU** | Não vale como substituto geral: resize 60,52 ms vs PIL 39,81 ms (pior); só ganha em texto/camadas frias. `CPU+readback` ≈ 6–12 ms | Baixo: sem EGL, portátil | Baixo (já implementado em `skia_gpu.py`), mas ganho incerto |
| 7 | **Zero-copy para o encoder (GPU→VAAPI via dma-buf / hwframe)** | Não medido. Removeria ~3,65 ms de readback + 4,36 ms de `convert("RGB").tobytes()` por quadro | Alto: partilha GPU com o encoder, formatos NV12/RGB, sincronização, risco de corrupção | Alto: integração AVFrame/hwupload e gestão de memória partilhada |

## Conclusão: vale integrar Skia GPU no render actual?

**Não no v6.1 entregue; vale apenas como backend parcial numa branch futura.**

Números que sustentam a decisão:

1. O desenho GPU é praticamente gratuito (0,02–0,39 ms por operação), mas o
   readback para RGBA custa ~3,65 ms e o caminho de encode actual custa mais
   4,36 ms. Para operações pequenas (texto display 64 px) o readback **anula
   o ganho**: GPU+read 4,97 ms contra PIL 1,62 ms (0,33×).
2. Para operações full-frame o ganho sobrevive ao readback: cover+zoom
   39,81 → 4,92 ms (8,09×) e grão 14,50 → 4,22 ms (3,44×). Estas duas
   operações respondem por uma fatia grande do perfil (resize 32 %,
   alpha_composite 38 %), pelo que há espaço real — mas o ganho end-to-end
   não foi medido e não se deve afirmar um fps final sem o medir.
3. O vídeo já fecha a 31,6 fps com 4 workers. O risco de alterar pixels de um
   vídeo entregue (o `Cover` faz LANCZOS para 1,22× e depois bilinear; o
   `drawImageRect` amostra com filtro linear) pesa mais do que o ganho
   teórico neste momento.

Recomendação prática, por ordem:

1. Aproveitar o paralelismo já feito e endurecer o cache de planos estáticos
   (risco nulo, ganho não medido).
2. Se for necessário mais velocidade, experimentar `zoompan`/`xfade` do
   ffmpeg num curto trecho e comparar com QA visual antes de tocar no render.
3. Só avançar com Skia GPU se um backend híbrido (GPU apenas para cover+grão,
   PIL para texto/legendas) for medido de ponta a ponta e aprovado por QA.
   Nunca substituir o texto por GPU isolado: o readback torna-o mais lento.
4. Zero-copy é a única forma de remover o readback, mas é a opção mais cara e
   arriscada; fica como investigação futura, não como próximo passo.

## Pendências / não medido

* Ganho de fps end-to-end de qualquer integração Skia/ffmpeg: **não medido**.
* Número de planos realmente estáticos e tempo ganho com cache: **não medido**.
* Qualidade visual de `zoompan`/`xfade` vs `Cover.frame`: **não avaliada**.
* Contenção GPU entre desenho Skia e encode VAAPI em render completo:
  **não medida** (só foram feitas medições curtas ≤ 10 iterações/operação).
