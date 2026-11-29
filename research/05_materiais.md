# 05 — Materiais: inventário, licenças e lacunas

**Estado:** 26 nov. 2026. Ficheiros em `assets/raw/` (originais) e `assets/derived/` (recortes). Atribuição completa em `assets/ATTRIBUTION.csv`.

## 1. Retratos (todos em domínio público, excepto indicado)

| Ficheiro | Pessoa | Autor / data | Resolução | Licença | Estado |
|---|---|---|---|---|---|
| `sadi_carnot.jpg` | Sadi Carnot | Louis-Léopold Boilly, 1813 | 1492×2012 | PD | OK |
| `lazare_carnot.jpg` | Lazare Carnot | Louis-Léopold Boilly | 1486×2000 | PD | OK |
| `clapeyron.png` | Émile Clapeyron | desconhecido | 237×344 | PD | **Baixa resolução** |
| `watt.jpg` | James Watt | Henry Howard | 2400×3056 | PD | OK |
| `joule2.jpg` | James Joule | gravura, *Popular Science Monthly* 5 | 2260×2778 | PD | OK |
| `kelvin2.jpg` | Lord Kelvin | Russell & Sons, 1906 | 1477×1992 | Sem restrições | OK |
| `clausius.jpg` | Rudolf Clausius | AIP/Lande Collection | 2845×3540 | CC0 | OK |
| `boltzmann4.jpg` | Ludwig Boltzmann | Leopold Bude | 946×1500 | PD | OK (usar em plano médio) |

## 2. Assinaturas

| Ficheiro | Pessoa | Licença | Estado |
|---|---|---|---|
| `sig_sadi.png` | Sadi Carnot | PD | OK |
| `sig_lazare.png` | Lazare Carnot | PD | OK |
| `sig_clausius.png` | Clausius | PD | OK |
| `sig_boltzmann.png` | Boltzmann | PD | OK |
| `sig_kelvin.png` | Kelvin | PD | OK |
| `sig_watt.png` | Watt | PD | OK |
| — | **Clapeyron** | — | **Não localizada** |
| — | **Joule** | — | **Não localizada** |

## 3. Autómatos e imaginário

| Ficheiro | Conteúdo | Licença | Estado |
|---|---|---|---|
| `vaucanson_duck2.jpg` | Interior do pato de Vaucanson (gravura) | PD | OK |
| `vaucanson_toys.jpg` | *Jouets mécaniques de Vaucanson* (gravura) | PD | OK |
| `jaquetdroz_writer.jpg` | O Escritor (fotografia moderna) | **CC BY-SA 4.0** | OK **se** o vídeo for CC BY-SA 4.0; caso contrário, substituir |
| `lamettrie.jpg` | Retrato de La Mettrie (mezzotinta) | CC0 | OK |
| `paley.jpg` | Retrato de Paley | PD | Cortar a barra de cor inferior |
| `guillotine.jpg` | Guilhotina, 1792 (gravura) | CC0 | OK |
| `ship.jpg` | Navio de guerra do séc. XVIII | CC0 | OK |
| `watt_painting.jpg` | Watt e a máquina a vapor (Lauder) | PD | OK, mas escuro; gradar |
| `clock.jpg` | Mostrador de pêndulo Lepaute | PD | OK (alternativa ao relógio programático) |

## 4. Cosmos (NASA, domínio público)

| Ficheiro | Conteúdo | Licença | Estado |
|---|---|---|---|
| `cmb.jpg` | WMAP 2012, radiação cósmica de fundo | PD (NASA) | OK |
| `deepfield.jpg` | Hubble Ultra Deep Field | PD (NASA/ESA) | OK |
| `solar.jpg` | Montagem do Sistema Solar | PD (NASA) | OK |
| `earth.jpg` | Terra, Apollo 17 | PD (NASA) | OK |

**Nota de rigor:** não existe “fotografia do Big Bang”. Usar a CMB como o fóssil observável do universo primordial, com legenda. Não usar uma imagem gerada por IA do Big Bang.

## 5. Fac-símiles

| Ficheiro | Obra | Fonte | Licença | Estado |
|---|---|---|---|---|
| `derived/carnot_1824_title.png` | *Réflexions…*, folha de rosto | IA `bub_gb_QX9iIWF3yOMC` | PD | OK |
| `derived/carnot_1824_p38_quote.png` | *Réflexions…*, p. 38 | IA, `page/n49` | PD | OK |
| `derived/lcarnot_1803_title.png` | *Principes…*, folha de rosto | IA `principesfondam00carngoog` | PD | OK |
| `derived/thomson_1852_p304.png` | Thomson, *Phil. Mag.* 4, p. 304 | IA `londonedinburghp04maga` | PD | OK |
| `derived/clapeyron_1837_fig1.png` | Clapeyron, Fig. 1 | IA `scientificmemoir37tayl` | PD | OK (ed. 1837) |
| `clausius_quote.png` | Clausius 1865, p. 400 | Wikimedia Commons | PD | OK |

## 6. Animação e som programáticos (originais)

| Elemento | Técnica | Estado |
|---|---|---|
| Relógio / contador de anos (Big Bang → 1789) | Python/PIL, desenho vectorial | A implementar |
| Gás de partículas a misturar-se (entropia) | Python/NumPy, 2D, sem física pesada | A implementar |
| Curva P–V fechada a ser percorrida | Python/PIL ou GLSL | A implementar |
| Textura de papel, vinheta, grão | Python/PIL, procedural | A implementar |
| Música ambiente | NumPy/ffmpeg, síntese aditiva e ruído filtrado | A implementar |
| Legendas e tipografia | PIL + fontes do sistema (Cormorant/EB Garamond a instalar ou DejaVu Serif) | A implementar |

## 7. Lacunas e decisões

1. **Clapeyron:** retrato de baixa resolução e sem assinatura. Proposta: usar o retrato em pequeno medalhão (≤ 300 px de altura no ecrã) e compensar com o fac-símile da Fig. 1. Não inventar assinatura.
2. **Joule:** sem assinatura localizada. Proposta: usar o retrato + uma frase curta, sem assinatura. Não fabricar.
3. **Jaquet-Droz:** a única imagem de qualidade é CC BY-SA 4.0. Proposta: licenciar o vídeo em CC BY-SA 4.0 (a Inércia permite indicar outra licença) ou substituir por uma silhueta desenhada. **Decisão no CHECKPOINT 1.**
4. **Clipes em movimento:** não foram descarregados clips de vapor/fábricas. Para o animático, usam-se pinturas e gravuras com movimento de câmara. Se forem necessários clips, procurar Prelinger/Internet Archive com licença PD e registar.
5. **Logótipo UC:** não usar sem autorização. Proposta: marca tipográfica “FCUL · LEBB” ou pedir o SVG oficial ao utilizador.
6. **Voz:** ver `06_inercia.md`. O TTS neural colide com a regra de IA da Inércia 2026.

## 7b. Decisões tomadas (CHECKPOINT 1 e 2)

- Voz final: espeak-ng (sem genAI), opção B — Mostra Wild.
- Licença final: CC BY-SA 4.0; mantém-se a fotografia CC BY-SA do Escritor.
- Clapeyron: aceite o retrato de baixa resolução em medalhão e a Fig. 1 da edição de 1837, declarada no ecrã e no `info.txt`.
- Sem logótipo nem marca da UC; a decisão anterior de usar «FCUL · LEBB» foi retirada no CHECKPOINT 2.
- O recorte da citações de Carnot foi apertado para ~13 palavras no então `build/config.yaml` (campo `crop`), sem apagar o original em `assets/derived/`. Esse ficheiro v0 foi removido na limpeza v6.2; a fonte de verdade actual é `demo/seta-do-tempo.yaml`.

## 8. Orçamento de tempo (realista)

- Pesquisa e verificação: feito (25–26 nov.).
- Guião, storyboard, amostras de voz: 27 nov.
- Animático v0: 28–29 nov.
- Polimento (shaders, tipografia, som): 30 nov.–1 dez.
- Entrega e QA: 2 dez. (margem de 2 dias até 4 dez.).
