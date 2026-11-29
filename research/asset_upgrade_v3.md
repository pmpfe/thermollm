# Upgrade de assets — refazimento v3 (26 de novembro de 2026)

Objetivo: substituir ficheiros de baixa resolução ou com artefactos por versões de fonte primária em domínio público/CC, mantendo os nomes exigidos pelo renderizador. Nenhum ficheiro novo foi gerado por IA. Os originais v2 foram preservados em `assets/raw/_previous_v2/` e `assets/derived/_previous_v2/` até à limpeza v6.2, quando esses arquivos locais foram removidos; a fonte de verdade passa a ser `assets/raw/_source_primary/` e `assets/ATTRIBUTION.csv`. O histórico técnico desta actualização mantém-se integralmente neste documento e em `CHANGELOG.md`.

## Ficheiros substituídos

| Ficheiro | Antes | Depois | Fonte | Licença | Por que é melhor |
|---|---|---|---|---|---|
| `assets/raw/clapeyron.png` | 237×344 | 318×557 | [Annales des Mines / annales.org](http://www.annales.org/archives/images/BenoitClapeyron.jpg) (o [detalhe no Commons](https://commons.wikimedia.org/wiki/File:BenoitClapeyron_(d%C3%A9tail).jpg) está classificado PD-old-70-expired) | Domínio público (PD-old; autor anónimo, séc. XIX) | Versão integral do retrato de Clapeyron a ler, com 62 % mais altura; o ficheiro anterior era uma miniatura de autor não identificado. Melhor enquadramento para o medalhão da cena S24. |
| `assets/raw/paley.jpg` | 1200×1825 | 2400×3044 | [Wikimedia Commons — William Paley by George Romney](https://commons.wikimedia.org/wiki/File:William_Paley_by_George_Romney.jpg), National Portrait Gallery, Londres (NPG 3659) | PD-Art (Romney morreu em 1802) | O dobro da resolução e **sem a barra de cores** da digitalização da Biblioteca Nacional do País de Gales. É uma pintura, não uma gravura — ver risco de crop abaixo. |
| `assets/raw/boltzmann4.jpg` | 946×1500 | 1632×2048 | [Wikimedia Commons — Boltzmann2.jpg](https://commons.wikimedia.org/wiki/File:Boltzmann2.jpg) (fotografia de 1902; [Uni. Frankfurt, via Wayback](https://web.archive.org/web/20061209230330/http://www.physik.uni-frankfurt.de/~jr/gif/phys/boltzmann2.jpg)) | Domínio público (PD-US) | Retrato de 1902 com nitidez muito superior; inclui a assinatura manuscrita na própria chapa, o que reforça a cena da lápide. |
| `assets/raw/earth.jpg` | 3000×3002 | 6750×6750 | [Wikimedia Commons — The Blue Marble, AS17-148-22727](https://commons.wikimedia.org/wiki/File:The_Blue_Marble,_AS17-148-22727.jpg) | PD-USGov-NASA | Negativo original Apollo 17 (AS17-148-22727), *featured picture* do Commons; mais de 4× a área de pixels, sem recorte e sem reconstrução. |
| `assets/raw/cmb.jpg` | 3840×1920 | 4096×2048 | [Wikimedia Commons — WMAP 2012.png](https://commons.wikimedia.org/wiki/File:WMAP_2012.png), NASA/WMAP | Domínio público (NASA) | O ficheiro anterior era apenas uma miniatura do mesmo PNG; agora é o original integral, mantida a proporção 2:1. |
| `assets/raw/guillotine.jpg` | 3840×2851 (folha inteira com legenda) | 2680×1910 (recorte da chapa) | [Wikimedia Commons — Guillotine élevée… G.22984(2)](https://commons.wikimedia.org/wiki/File:Guillotine_%C3%A9lev%C3%A9e_en_place_du_Carrousel,_le_13_ao%C3%BBt_1792,_servant_%C3%A0_punir_les_conspirateurs_et_ennemis_de_la_Patrie,_G.22984(2).jpg), Musée Carnavalet / Paris Musées | CC0 | Digitalização original 3982×2956 recortada apenas à área gravada: desaparecem a legenda «13 août 1792», o carimbo `G.22984` e as margens danificadas. A cena ocupa agora todo o quadro. |
| `assets/raw/jaquetdroz_writer.jpg` | 960×1280 | 9000×12000 (EXIF aplicado) | [Wikimedia Commons — Jaquet Droz automata - Writer](https://commons.wikimedia.org/wiki/File:Jaquet_Droz_automata_-_Writer.jpg), fotografia de Gre regiment, 2023 | CC BY-SA 4.0 | O ficheiro antigo era uma miniatura; agora é a fotografia original, com detalhe mecânico plenamente legível em plano inteiro. Mesma proporção 3:4. |
| `assets/derived/carnot_1824_title.png` | 2000×2900 | 2250×3260 | [Internet Archive — `bub_gb_QX9iIWF3yOMC`, p. 10](https://archive.org/details/bub_gb_QX9iIWF3yOMC/page/n10), JP2 nativo | Domínio público (obra de 1824) | Recorte feito diretamente do JP2: título «RÉFLEXIONS» completo no topo, sem a marca d'água «Digitized by Google», mesma proporção do ficheiro antigo. |
| `assets/derived/carnot_1824_p38_quote.png` | 1900×750 | 1900×750 | [Internet Archive — `bub_gb_QX9iIWF3yOMC`, p. 49](https://archive.org/details/bub_gb_QX9iIWF3yOMC/page/n49), JP2 nativo | Domínio público (obra de 1824) | Mesmo enquadramento e dimensões, mas obtido por recorte de pixels nativos em vez de reamostragem: o texto itálico da p. 38 ficou visivelmente mais nítido. |

## Riscos para o renderizador (crops / proporção)

- `paley.jpg`: 0,66 → 0,79. O crop `(0.03, 0.02, 0.97, 0.86)` da cena S10 passa a cortar ~14 % do terço inferior da pintura (ropa/peak do retrato, sem perda do rosto). Se se preferir manter a gravura de Samuel Freeman, basta recortar a barra de cores do original NLW — nesse caso é necessário novo ficheiro e coordenação de nome.
- `boltzmann4.jpg`: 0,63 → 0,80. A placa da cena S35 fica mais larga (≈700 px em vez de ≈555 px a 880 px de altura); a assinatura manuscrita aparece dentro da imagem **e** como assinatura sobreposta pelo renderizador — pode ser duplicação visual.
- `clapeyron.png`: 0,69 → 0,57. O medalhão de S24 fica mais estreito (≈320 px em vez de ≈385 px a 560 px de altura), com o busto maior no quadro.
- `guillotine.jpg`: 1,35 → 1,40. O crop `(0.02, 0.01, 0.98, 0.96)` da cena S03 agora incide sobre a chapa já limpa; recomenda-se verificar se não corta demasiado das bordas da gravura.
- `earth.jpg`: 0,999 → 1,000; `cmb.jpg`, `jaquetdroz_writer.jpg`, `carnot_1824_title.png` e `carnot_1824_p38_quote.png`: sem alteração de proporção relevante.
- `cmb.jpg` continua a ser dados PNG com extensão `.jpg`, exactamente como no v2 (o renderizador abre com PIL, sem problema).

## Assets que ficaram iguais

| Asset(s) | Motivo |
|---|---|
| `sadi_carnot.jpg`, `lazare_carnot.jpg` | Já são os originais do Commons (Boilly, 1492×2012 e 1486×2000); não existe versão PD de maior resolução verificada nesta pesquisa. |
| `watt.jpg` | 2400×3056 é a resolução original do retrato de Henry Howard no Commons/NPG. Alternativas maiores encontradas (LCCN 3611×4491, gravuras Wellcome CC BY 4.0, Raeburn 3012×3584) são **imagens diferentes** ou trocam uma pintura PD por outra cena; mantido para não alterar a identidade visual da cena S16. |
| `watt_painting.jpg` | 3840×2347 é o ficheiro original do Google Art Project/Commons (Lauder). |
| `joule2.jpg`, `kelvin2.jpg`, `kelvin.jpg`, `clausius.jpg`, `lamettrie.jpg`, `ship.jpg`, `clock.jpg`, `vaucanson_toys.jpg`, `vaucanson_duck2.jpg` | Já correspondem aos originais das instituições de origem (Commons, Rijksmuseum, Wellcome/NLW); nenhuma versão superior em domínio público/CC foi confirmada nesta passagem. |
| `sig_*.png` (6 assinaturas) | Já renderizadas a 3840 px de largura a partir dos SVG do Commons; não há ganho em substituir. |
| `deepfield.jpg`, `solar.jpg` | Originais NASA/ESA no Commons (3100×3100 e 2000×2445); mantidos. |
| `clausius_quote.png` | Fac-símile do Commons já em 3397×2760, com o crop da cena S29 calibrado para esse ficheiro. |
| `derived/lcarnot_1803_title.png`, `derived/thomson_1852_p304.png`, `derived/clapeyron_1837_fig1.png` | Os crops actuais estão calibrados no timeline e são suficientes para o ecrã. Existem JP2 de maior resolução no Internet Archive para os dois últimos, mas o ganho exigiria recalibrar crops e rever textos; ficam para uma passagem futura, não verificada aqui. |

## Verificação de licenças

Todos os ficheiros substituídos vêm de: domínio público (obras anteriores a 1929, NASA, scans do Internet Archive), CC0 (BnF/Paris Musées via Commons) ou CC BY-SA 4.0 (fotografia do Escritor de Jaquet-Droz, já atribuída no vídeo). **Nenhum é gerado por IA.** Foi verificada e rejeitada uma substituição para Boltzmann com a imagem AIP `Portrait of Ludwig Boltzmann.jpg` (2409×3269): a licença é um *custom attribution* da AIP, não PD/CC, pelo que não foi usada. A linha `assets/licenses/*.json` de cada ficheiro alterado foi atualizada com a nova fonte, dimensões e data de acesso.
