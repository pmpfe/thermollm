"""Linha temporal da versão 0.4 — «A Seta do Tempo».

As falas e os tempos de entrada vêm de script/GUIAO.md (CHECKPOINT 2).
A montagem começa com um cartão de título de 3 s; todas as entradas do
guião são deslocadas por OFFSET. A duração final é 4:58.

Este ficheiro é a única fonte de verdade da montagem: o renderizador lê
daqui os planos e de build/audio/timing.json as falas e as durações.
"""

OFFSET = 3.0
TOTAL = 298.0

# Cenas: (início, numeral, nome)
SCENES = [
    (0.0, "", "PRÓLOGO"),
    (19.0, "I", "O IMAGINÁRIO DOS AUTÓMATOS"),
    (69.0, "II", "A EXPERIÊNCIA"),
    (113.0, "III", "A ABSTRAÇÃO"),
    (169.0, "IV", "AS LEIS"),
    (205.0, "V", "O COSMO"),
    (247.0, "VI", "TEASER"),
]

# Falas que já aparecem como texto no ecrã (não levam legenda).
NO_SUB = {"L10", "L11", "L16", "L27", "L28", "L33", "L34", "L35",
          "L36", "L37", "L38", "L39", "L40"}
# L31 voltou a ter legenda: a narração já não repete a frase do fac-símile.

# Falas de interpretação/especulação: legenda em itálico + losango.
SPEC_LINES = {"L09", "L10", "L11", "L13", "L23", "L28", "L36", "L37", "L38", "L39"}


def M(z0, z1, fx0=0.5, fy0=0.5, fx1=0.5, fy1=0.5):
    """Movimento de câmara: zoom e foco inicial/final (0–1)."""
    return dict(z0=z0, z1=z1, fx0=fx0, fy0=fy0, fx1=fx1, fy1=fy1)


def S(ident, start, end, kind, **kw):
    d = dict(id=ident, start=float(start), end=float(end), kind=kind,
             trans="dissolve", trans_dur=0.65, sub="dark")
    d.update(kw)
    return d


SHOTS = [
    # ── PRÓLOGO ────────────────────────────────────────────────────────────
    S("S00", 0.0, 3.0, "title",
      title="A SETA DO TEMPO",
      subtitle="notas sobre o limite das máquinas",
      kicker="vídeo-ensaio · 2026",
      trans="cut", sub="none"),

    S("S01", 3.0, 7.0, "full", asset="cmb.jpg",
      motion=M(1.10, 1.00, 0.50, 0.48, 0.52, 0.50),
      label=dict(kicker="o universo primordial", name="Radiação cósmica de fundo",
                 note="~13,8 mil milhões de anos"),
      label_light=True,
      foot="NASA / WMAP Science Team · domínio público",
      sub="light", trans="dissolve", trans_dur=0.9),

    # O relógio entra QUANDO a narração fala de medir o tempo (L02, 8,5 s)
    # e o díptico acompanha «E a imitar a vida» (L03, 13,0 s).
    S("S02", 7.0, 10.5, "clock", asset="clock.jpg", crop=(0.02, 0.01, 0.98, 0.97),
      layout="plate-left", plate_h=820,
      label=dict(kicker="o tempo medido", name="Pendule Lepaute",
                 dates="Paris, séc. XVIII"),
      foot="Musée du Louvre / J.-A. Lepaute · domínio público",
      sub="dark"),

    S("S03", 10.5, 13.5, "diptych",
      left=dict(asset="guillotine.jpg", crop=(0.00, 0.00, 1.00, 1.00),
                caption="Paris, 1792"),
      right=dict(asset="ship.jpg", crop=(0.01, 0.01, 0.99, 0.99),
                 caption="o mundo, em gravura"),
      foot="guilhotina: Musée Carnavalet / Paris Musées · CC0 · navio: Rijksmuseum · CC0",
      sub="dark"),

    S("S04", 13.5, 16.5, "full", asset="deepfield.jpg",
      motion=M(1.00, 1.10, 0.48, 0.52, 0.52, 0.48),
      foot="NASA / ESA · domínio público",
      sub="light"),

    S("S05", 16.5, 19.0, "full", asset="earth.jpg",
      motion=M(1.10, 1.00, 0.50, 0.50, 0.50, 0.50),
      label=dict(kicker="o nosso ponto de partida", name="Terra",
                 note="Apollo 17, 1972"),
      label_light=True,
      foot="NASA / Apollo 17 · domínio público",
      sub="light", trans_dur=0.8),

    # ── I. AUTÓMATOS ───────────────────────────────────────────────────────
    S("S06", 19.0, 25.0, "plate", asset="vaucanson_toys.jpg",
      crop=(0.02, 0.01, 0.98, 0.99),
      layout="plate-right", plate_h=820, pan=(0.0, 1.0),
      label=dict(kicker="século XVIII", name="Jouets mécaniques",
                 note="brinquedos que imitavam gestos e funções"),
      foot="gravura, séc. XVIII · domínio público",
      sub="dark", trans_dur=0.8),

    S("S07", 25.0, 30.0, "dossier", asset="vaucanson_duck2.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      fac="derived/vaucanson_1742_p22_imitation.png",
      fac_caption="Vaucanson, An Account of the Mechanism of an Automaton, 1742, p. 22",
      fac_translation="«Só pretendo imitar o mecanismo dessa acção.»",
      plate_h=540,
      label=dict(kicker="o pato digeridor", name="Vaucanson",
                 dates="c. 1739", note="simulava a digestão com um mecanismo oculto"),
      foot="gravura do interior · domínio público · trad. própria",
      sub="dark"),

    S("S08", 30.0, 37.0, "full", asset="jaquetdroz_writer.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      motion=M(1.04, 1.00, 0.50, 0.46, 0.50, 0.50),
      label=dict(kicker="c. 1770", name="Jaquet-Droz · O Escritor",
                 note="cames: discos com saliências que guiam a pena · "
                      "um programa gravado em metal"),
      label_light=True,
      foot="foto do Escritor: Gre regiment · CC BY-SA 4.0",
      sub="light", trans_dur=0.8),

    S("S09", 37.0, 42.0, "dossier", asset="lamettrie.jpg",
      crop=(0.04, 0.02, 0.96, 0.98),
      fac="derived/lamettrie_1748_p7_quote.png",
      fac_caption="J. O. de La Mettrie, L’Homme machine, 1748 (original de 1747), p. 7",
      fac_translation="«O homem é uma máquina tão composta que não se pode definir de imediato.»",
      plate_h=540,
      label=dict(kicker="1747", name="Julien Offray de La Mettrie",
                 dates="1709–1751", note="L’Homme machine (1747): o homem como máquina"),
      foot="retrato: Rijksmuseum · CC0 · trad. própria",
      sub="dark"),

    S("S10", 42.0, 48.0, "dossier", asset="paley.jpg",
      crop=(0.01, 0.01, 0.99, 0.99),
      fac="derived/paley_1802_p3_watchmaker.png",
      fac_caption="W. Paley, Natural Theology, 1802, p. 3",
      fac_translation="«O relógio devia ter um relojoeiro: alguém o fez para o fim que serve.»",
      plate_h=540,
      label=dict(kicker="1802", name="William Paley",
                 dates="1743–1805", note="Natural Theology (1802): a analogia do relojoeiro"),
      foot="pintura: George Romney · NPG 3659 · PD-Art · trad. própria",
      sub="dark"),

    S("S11", 48.0, 55.0, "collage", asset="lazare_carnot.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      inset=dict(asset="lcarnot_1803_title.png", crop=(0.00, 0.00, 1.00, 1.00),
                 height=380),
      inset2=dict(asset="lcarnot_1803_p255_choc.png",
                  crop=(0.00, 0.00, 1.00, 1.00), height=110,
                  caption="L. Carnot, Principes…, 1803, p. 255 · trad. própria"),
      signature="sig_lazare.png",
      label=dict(kicker="engenheiro e revolucionário", name="Lazare Carnot",
                 dates="1753–1823", note="talvez tenha procurado o limite das máquinas de vapor",
                 spec=True),
      foot="retrato: L.-L. Boilly · domínio público · folha de 1803 completa",
      sub="dark", trans_dur=0.8),

    S("S12", 55.0, 59.0, "full", asset="jaquetdroz_writer.jpg",
      crop=(0.06, 0.02, 0.94, 0.98),
      motion=M(1.06, 1.00, 0.50, 0.48, 0.50, 0.50),
      darken=0.35, blur=3.0,
      title="Se uma máquina imita a vida,\no que é a vida?",
      title_align="left",
      spec=True, sub="none",
      foot="CC BY-SA 4.0"),

    S("S13", 59.0, 69.0, "title",
      title="Se uma máquina imita a vida,\no que é a vida?",
      title_size=76,
      second="E quem a montou?",
      spec=True, sub="none",
      ghost="jaquetdroz_writer.jpg",
      trans="paper", trans_dur=0.9),

    # ── II. A EXPERIÊNCIA ──────────────────────────────────────────────────
    S("S14", 69.0, 76.0, "full", asset="watt_painting.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      motion=M(1.02, 1.08, 0.46, 0.50, 0.54, 0.50),
      foot="James Eckford Lauder, 1859 · domínio público",
      sub="light", trans="paper", trans_dur=0.9),

    S("S15", 76.0, 82.0, "full", asset="watt_painting.jpg",
      crop=(0.30, 0.20, 0.88, 0.95),
      motion=M(1.00, 1.10, 0.55, 0.45, 0.45, 0.55),
      foot="James Eckford Lauder, 1859 · domínio público",
      sub="light"),

    S("S16", 82.0, 88.0, "plate", asset="watt.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      layout="plate-right", plate_h=780,
      signature="sig_watt.png",
      label=dict(kicker="a máquina aperfeiçoada", name="James Watt",
                 dates="1736–1819", note="aperfeiçoou a máquina a vapor para as fábricas"),
      foot="retrato: Henry Howard · domínio público",
      sub="dark"),

    S("S17", 88.0, 97.0, "plate", asset="carnot_1824_title.png",
      crop=(0.00, 0.00, 1.00, 1.00),
      layout="plate-left", plate_h=820,
      label=dict(kicker="Paris, 1824", name="Réflexions",
                 note="sur la puissance motrice du feu"),
      foot="Sadi Carnot · domínio público",
      sub="dark"),

    S("S18", 97.0, 113.0, "quote", asset="carnot_1824_p38_quote.png",
      crop=(0.00, 0.00, 1.00, 1.00),
      highlight=(0.16, 0.24, 0.95, 0.63),
      caption="S. Carnot, Réflexions…, 1824, p. 38",
      quote="«A potência motriz do calor é independente dos agentes\nempregados para a realizar».",
      foot="trad. própria · 13 palavras",
      sub="dark", trans_dur=0.9),

    # ── III. A ABSTRAÇÃO ───────────────────────────────────────────────────
    # S19 é o único plano com o retrato de Sadi: crop integral, sem cortar
    # a cabeça. S20 passa a cartão, para não repetir a imagem em sépia/frio.
    S("S19", 113.0, 120.0, "plate", asset="sadi_carnot.jpg",
      crop=(0.02, 0.00, 0.98, 1.00),
      layout="plate-right", plate_h=800,
      signature="sig_sadi.png",
      label=dict(kicker="1796–1832", name="Sadi Carnot",
                 note="formulou o limite do rendimento do calor"),
      foot="litografia de L.-L. Boilly · domínio público",
      sub="dark", trans="paper", trans_dur=0.9),

    S("S20", 120.0, 127.0, "title",
      title="Qual é o limite?",
      subtitle="não o melhor motor — o teto de todas as máquinas",
      kicker="a pergunta de Carnot",
      spec=True, sub="none"),

    S("S21", 127.0, 134.0, "quote", asset="carnot_1824_p38_quote.png",
      crop=(0.00, 0.00, 1.00, 1.00),
      highlight=(0.16, 0.24, 0.95, 0.63),
      caption="S. Carnot, Réflexions…, 1824, p. 38",
      quote="«A potência motriz do calor é independente dos agentes\nempregados para a realizar».",
      foot="trad. própria · 13 palavras",
      sub="dark"),

    S("S22", 134.0, 141.0, "bars",
      foot="esquema · sem equações",
      sub="dark"),

    S("S23", 141.0, 148.0, "plate", asset="clapeyron_1837_fig1.png",
      crop=(0.00, 0.00, 1.00, 1.00),
      layout="center", plate_h=660,
      label=dict(kicker="1834 · ed. inglesa de 1837", name="Clapeyron",
                 note="traduziu o argumento numa curva P–V fechada"),
      foot="fig. 1, Scientific Memoirs, 1837 · domínio público",
      sub="dark"),

    S("S24", 148.0, 154.0, "medallion", asset="clapeyron.png",
      crop=(0.06, 0.02, 0.94, 0.62),
      label=dict(kicker="1799–1864", name="Émile Clapeyron",
                 note="deu forma gráfica ao ciclo"),
      foot="retrato: autor e data não confirmados · domínio público",
      sub="dark"),

    S("S25", 154.0, 169.0, "curve",
      spec=True,
      foot="desenho programático · sem equações",
      sub="dark"),

    # ── IV. AS LEIS ────────────────────────────────────────────────────────
    S("S26", 169.0, 175.0, "dossier", asset="joule2.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      fac="derived/joule_1843_p839_equivalent.png",
      fac_caption="J. P. Joule, On the Mechanical Equivalent of Heat, 1843, p. 839",
      fac_translation="«Entre os dois há sempre uma relação constante.»",
      plate_h=540,
      label=dict(kicker="1818–1889", name="James Prescott Joule",
                 note="mostrou que calor e trabalho são equivalentes"),
      foot="gravura, Popular Science Monthly · domínio público · trad. própria",
      sub="dark", trans="paper", trans_dur=0.8),

    S("S27", 175.0, 181.0, "plate", asset="kelvin2.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      layout="plate-left", plate_h=800,
      signature="sig_kelvin.png",
      label=dict(kicker="1824–1907", name="William Thomson",
                 note="formulou a dissipação da energia mecânica (1852)"),
      foot="foto: Russell & Sons, 1906 · sem restrições conhecidas",
      sub="dark", trans="cut"),

    S("S28", 181.0, 189.0, "plate", asset="clausius.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      layout="plate-right", plate_h=800,
      signature="sig_clausius.png",
      label=dict(kicker="1822–1888", name="Rudolf Clausius",
                 note="introduziu a palavra entropia em 1865"),
      foot="AIP Emilio Segrè Visual Archives · CC0",
      sub="dark", trans="cut"),

    S("S29", 189.0, 199.0, "quote", asset="clausius_quote.png",
      crop=(0.525, 0.790, 0.965, 0.958),
      highlight=(0.00, 0.62, 1.00, 1.00),
      plate_y=200,
      caption="R. Clausius, Annalen der Physik, 1865, p. 400",
      quote="«A energia do mundo é constante.\nA entropia do mundo tende para um máximo».",
      foot="trad. própria · 14 palavras",
      sub="dark", trans="paper", trans_dur=0.8),

    S("S30", 199.0, 205.0, "arrow",
      caption="o sentido do tempo",
      spec=True,
      foot="sobre Clausius, 1865",
      sub="none"),

    # ── V. O COSMO ─────────────────────────────────────────────────────────
    S("S31", 205.0, 211.0, "particles",
      caption="a mistura não se desfaz",
      foot="esquema programático",
      sub="dark", trans="paper", trans_dur=0.9),

    S("S32", 211.0, 221.0, "full", asset="deepfield.jpg",
      motion=M(1.00, 1.12, 0.48, 0.50, 0.52, 0.50),
      foot="NASA / ESA · domínio público",
      sub="light"),

    S("S33", 221.0, 227.0, "plate", asset="cmb.jpg",
      crop=(0.04, 0.04, 0.96, 0.96),
      layout="center", plate_h=500,
      label=dict(kicker="o fóssil do universo primordial", name="Radiação cósmica de fundo",
                 note="uma imagem observável, não uma fotografia do Big Bang"),
      foot="NASA / WMAP · domínio público",
      sub="dark"),

    S("S34", 227.0, 233.0, "quote", asset="thomson_1852_p304.png",
      crop=(0.045, 0.20, 0.955, 0.842),
      highlight=(0.00, 0.00, 1.00, 0.22),
      plate_y=90,
      caption="W. Thomson, Philosophical Magazine, 1852, p. 304",
      quote="«Uma tendência universal da natureza\npara a dissipação da energia mecânica».",
      foot="título original · trad. própria",
      sub="dark"),

    S("S35", 233.0, 247.0, "boltzmann", asset="boltzmann4.jpg",
      crop=(0.02, 0.02, 0.98, 0.98),
      label=dict(kicker="1844–1906", name="Ludwig Boltzmann",
                 note="contou os modos de distribuir a energia (1877)"),
      fac="derived/boltzmann_1896_p115_wahrscheinlichkeit.png",
      fac_caption="L. Boltzmann, Vorlesungen über Gastheorie, 1896, p. 115",
      fac_translation="«Esta fórmula é agora obtida por simples contagem.»",
      formula="S = k log W",
      formula_note="notação de Planck · a lápide é posterior",
      foot="fotografia, 1902 · domínio público · trad. própria",
      sub="dark", trans="paper", trans_dur=0.9),

    # ── VI. TEASER ─────────────────────────────────────────────────────────
    S("S36", 247.0, 256.0, "recap", line=1, line_id="L33", sub="none",
      trans="paper", trans_dur=0.9),
    S("S37", 256.0, 262.0, "recap", line=2, line_id="L34", sub="none"),
    S("S38", 262.0, 269.0, "recap", line=3, line_id="L35", sub="none"),

    S("S39", 269.0, 275.0, "question",
      text="Que limites tem\numa máquina que pensa?", line_id="L36",
      foot="Landauer, 1961: apagar um bit tem um custo mínimo",
      spec=True, sub="none", trans="paper", trans_dur=0.9),
    S("S40", 275.0, 281.0, "question",
      text="Há um limite para o silício\ne para o neurónio?", line_id="L37",
      spec=True, sub="none"),
    S("S41", 281.0, 287.0, "question",
      text="E se informação e física\nfossem o mesmo?", line_id="L38",
      foot="Shannon 1948 · Jaynes 1957 · Wheeler 1990 ·\nVopson 2022–23, hipótese contestada",
      spec=True, sub="none"),

    S("S42", 287.0, 294.0, "statement",
      text="Talvez o universo, ao construir-se,\nseja o modo de se conhecer.", line_id="L39",
      spec=True, sub="none", trans="paper", trans_dur=1.0),

    S("S43", 294.0, 298.0, "closing",
      text="Falta o Carnot\nda máquina que pensa.", line_id="L40",
      subtitle="Um modelo que revela os limites e o potencial do pensamento "
               "— humano e artificial — e o que os distingue.",
      sub="none", trans="paper", trans_dur=1.0),
]
