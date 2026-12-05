"""Guião, temporização (8m 00s) e créditos dinâmicos v8.4 — «Conquistar o tempo»."""

from __future__ import annotations

SCENES = [
    {
        "id": "SC01_intro",
        "num": 1,
        "title": "Conquistar o tempo",
        "bg": "primordial",
        "dur": 8.0,
        "footers": [],
    },
    {
        "id": "SC02_inicio",
        "num": 2,
        "title": "Início do tempo",
        "bg": "primordial",
        "dur": 16.0,
        "beats": [
            (0.4, 7.8, "Sabemos que o tempo começou antes dos relógios."),
            (8.0, 16.0, "Antes das máquinas, antes dos animais e antes dos homens."),
        ],
        "footers": [
            (0.0, 5.6, "Radiação Cósmica de Fundo · WMAP (NASA · PD)"),
            (5.6, 11.2, "Nebulosa da Carina (NASA / ESA · PD)"),
            (11.2, 16.0, "Planeta Terra · Apollo 17 (NASA · PD)"),
        ],
    },
    {
        "id": "SC03_vida",
        "num": 3,
        "title": "Vida",
        "bg": "primordial_bio",
        "dur": 18.0,
        "beats": [
            (0.4, 8.8, "Sabemos que passou muito tempo até o universo produzir vida:"),
            (9.0, 18.0, "plantas, animais e humanos."),
        ],
        "footers": [
            (0.0, 3.6, "Animação vectorial: célula procariota"),
            (3.6, 7.2, "Animação vectorial: célula eucariota"),
            (7.2, 10.8, "Animação vectorial: organismo multicelular simples"),
            (10.8, 14.4, "Animação vectorial: cordado / vertebrado"),
            (14.4, 18.0, "Animação vectorial: ser humano"),
        ],
    },
    {
        "id": "SC04_natureza",
        "num": 4,
        "title": "Homens e Natureza",
        "bg": "earth_ochre",
        "dur": 19.0,
        "beats": [
            (0.4, 8.0, "Para sobreviver, espantados de chegar, usámos a natureza."),
            (8.2, 19.0, "Servimo-nos do fogo quando precisamos de calor, de pedras e paus para nos proteger e alimentar, caçando, cultivando."),
        ],
        "footers": [
            (0.0, 8.2, "Louis Figuier, L'Homme primitif (1870 · PD)"),
            (8.2, 19.0, "Biface acheulense · Muséum de Toulouse (CC BY-SA 4.0)"),
        ],
    },
    {
        "id": "SC05_escrita",
        "num": 5,
        "title": "Escrita, Ciência e Arte",
        "bg": "earth_stone",
        "dur": 18.0,
        "beats": [
            (0.4, 8.8, "Aprendemos também a representar o que vemos,"),
            (9.0, 18.0, "e começámos a modificar e partilhar essas representações."),
        ],
        "footers": [
            (0.0, 4.6, "Gruta de Lascaux (~17 000 a.C. · PD)"),
            (4.6, 9.2, "Tábua babilónica Plimpton 322 (~1800 a.C. · PD)"),
            (9.2, 13.8, "Euclides, Elementos · Papiro P.Oxy. I 29 (PD)"),
            (13.8, 18.0, "Mecanismo de Anticítera (~100 a.C. · CC BY 2.5)"),
        ],
    },
    {
        "id": "SC06_arquitectura",
        "num": 6,
        "title": "Tecnologia, Arquitectura, Civilização",
        "bg": "earth_stone",
        "dur": 24.0,
        "beats": [
            (0.4, 10.2, "Começámos a perceber melhor a natureza, e o próprio humano."),
            (10.4, 24.0, "E com isso fomos desenvolvendo cada vez mais capacidade de transformar o mundo em função do que pensamos."),
        ],
        "footers": [
            (0.0, 4.6, "Stonehenge (~2500 a.C. · CC BY-SA 4.0)"),
            (4.6, 10.4, "Homem de Vitrúvio · Leonardo da Vinci (~1490 · PD)"),
            (10.4, 13.8, "Aqueduto Pont du Gard (séc. I · CC BY-SA 3.0)"),
            (13.8, 17.2, "Máquina de movimento perpétuo · Villard de Honnecourt (~1230 · PD)"),
            (17.2, 20.6, "Mosteiro da Batalha (1386 · CC BY-SA 3.0)"),
            (20.6, 24.0, "Relógio Astronómico de Praga (1410 · CC BY-SA 4.0)"),
        ],
    },
    {
        "id": "SC07_newton",
        "num": 7,
        "title": "A revolução mecânica (séc. XVII)",
        "bg": "prussian",
        "dur": 22.0,
        "beats": [
            (0.4, 10.6, "No século XVII, desenvolve-se e consolida-se a mecânica newtoniana.\nOs humanos já navegavam o planeta todo."),
            (10.8, 22.0, "Passaram a transcendê-lo: uma mesma lei matemática conduz os fenómenos da terra e do céu."),
        ],
        "footers": [
            (0.0, 5.4, "Navio de guerra · Rijksmuseum (CC0)"),
            (5.4, 10.8, "Joan Blaeu, Atlas Maior (1664 · PD)"),
            (10.8, 16.4, "Andreas Cellarius, Harmonia Macrocosmica (1660 · PD)"),
            (16.4, 22.0, "Isaac Newton, Philosophiæ Naturalis Principia Mathematica (1687 · CC0)"),
        ],
    },
    {
        "id": "SC08_instrumentos",
        "num": 8,
        "title": "Os instrumentos (sécs. XVII, XVIII)",
        "bg": "prussian",
        "dur": 20.0,
        "beats": [
            (0.4, 9.0, "Os instrumentos ampliam a navegação e a medição, revelam mundos novos."),
            (9.2, 20.0, "Passamos a conseguir ver o que é grande e distante, e o que é minúsculo e interior."),
        ],
        "footers": [
            (0.0, 9.0, "Telescópio de William Herschel (1789 · Wellcome Collection · CC BY 4.0)"),
            (9.0, 14.6, "Robert Hooke, Micrographia — microscópio e células de cortiça (1665 · PD)"),
            (14.6, 20.0, "Maria Sibylla Merian, Metamorphosis insectorum Surinamensium (1705 · PD)"),
        ],
    },
    {
        "id": "SC09_tempo",
        "num": 9,
        "title": "O tempo (sécs. XVII, XVIII)",
        "bg": "prussian_clock",
        "dur": 18.5,
        "beats": [
            (0.4, 8.8, "O tempo, em especial, passa a ser medido com precisão."),
            (9.0, 18.5, "Os relógios passam a organizar o trabalho e a vida urbana."),
        ],
        "footers": [
            (0.0, 8.8, "Cronómetro marítimo de John Harrison (CC BY-SA 4.0) · Pêndulo 1 Hz"),
            (8.8, 13.8, "Relógio de mesa, Estocolmo (c. 1760 · CC0)"),
            (13.8, 18.5, "Torre do Gros-Horloge, Ruão (CC BY-SA 3.0)"),
        ],
    },
    {
        "id": "SC10_trabalho",
        "num": 10,
        "title": "As máquinas e o trabalho (séc. XVIII)",
        "bg": "bronze_draft",
        "dur": 22.0,
        "beats": [
            (0.4, 9.6, "As máquinas dominam a agricultura e a fiação, numa primeira revolução industrial."),
            (9.8, 22.0, "O trabalho mecânico supera o braçal, na força bruta e na precisão. O homem tem cada vez mais poder sobre a natureza."),
        ],
        "footers": [
            (0.0, 5.0, "Spinning Jenny, James Hargreaves (CC BY-SA 3.0)"),
            (5.0, 9.8, "Semeadora mecânica de Jethro Tull (1762 · PD)"),
            (9.8, 15.8, "Moinho de água · Encyclopédie de Diderot e d'Alembert (PD)"),
            (15.8, 22.0, "Soho Manufactory, Birmingham — Boulton & Watt (PD)"),
        ],
    },
    {
        "id": "SC11_homem_maquina",
        "num": 11,
        "title": "As máquinas e o homem (séc. XVIII)",
        "bg": "prussian_clock",
        "dur": 30.0,
        "beats": [
            (0.4, 8.6, "Os autómatos sofisticados escrevem e desenham."),
            (8.8, 15.2, "Os anatomistas decompõem os homens, e vão compreendendo os mecanismos do corpo."),
            (15.4, 21.2, "La Mettrie vê o corpo como máquina."),
            (21.4, 30.0, "Que diferença há afinal entre homens e máquinas?\nPaley propõe que o homem é um relógio, Deus o relojoeiro."),
        ],
        "footers": [
            (0.0, 4.4, "Autómato Escritor de Pierre Jaquet-Droz, Neuchâtel (CC BY-SA 4.0)"),
            (4.4, 8.8, "Mecanismo interno do Escritor de Jaquet-Droz (CC BY-SA 4.0)"),
            (8.8, 15.2, "Bernhard Siegfried Albinus, Tabulae sceleti et musculorum (1747 · CC BY 4.0)"),
            (15.2, 21.2, "Julien Offray de La Mettrie, L'Homme Machine (1748 · CC0)"),
            (21.2, 30.0, "William Paley, Natural Theology (1802 · PD)"),
        ],
    },
    {
        "id": "SC12_vapor",
        "num": 12,
        "title": "O Vapor (sécs. XVIII e XIX)",
        "bg": "forge_amber",
        "dur": 20.0,
        "beats": [
            (0.4, 9.0, "À força extraída dos ventos e dos rios, junta-se a força do fogo."),
            (9.2, 20.0, "Entre pioneiros como Papin, Newcomen e James Watt, a máquina a vapor arranca a revolução industrial."),
        ],
        "footers": [
            (0.0, 5.2, "Denis Papin, óleo de Johann Peter Engelhard (1689 · PD)"),
            (5.2, 9.2, "Motor atmosférico de Newcomen · gravura de Henry Beighton (1717 · PD)"),
            (9.2, 20.0, "James Watt e o motor a vapor, Robert Scott Lauder · assinatura (PD)"),
        ],
    },
    {
        "id": "SC13_lazare",
        "num": 13,
        "title": "Lazare Carnot (séc. XVIII)",
        "bg": "forge_iron",
        "dur": 28.5,
        "beats": [
            (0.4, 10.0, "Em França, Lazare Carnot reflete e escreve sobre as máquinas e o trabalho.\nVê que as máquinas não criam o trabalho, só o transformam."),
            (10.2, 18.6, "Na transformação há perdas: atrito e colisão das peças, que se desgastam."),
            (18.8, 28.5, "Por essas perdas, nenhuma máquina pode manter movimento perpétuo, e todas param.\nO tempo vence as máquinas, como as pessoas."),
        ],
        "footers": [
            (0.0, 5.2, "Lazare Carnot, Louis-Léopold Boilly · assinatura (PD)"),
            (5.2, 10.2, "Lazare Carnot, Principes fondamentaux de l'équilibre et du mouvement (1803 · PD)"),
            (10.2, 14.6, "Lazare Carnot, op. cit., p. 255 («déperdition de forces vives» · 1803 · PD)"),
            (14.6, 18.8, "Animação esquemática: atrito, desgaste e perda de rendimento"),
            (18.8, 28.5, "Animação esquemática: engrenagens acopladas em desaceleração até à paragem"),
        ],
    },
    {
        "id": "SC14_sadi",
        "num": 14,
        "title": "Sadi Carnot (sécs. XVIII e XIX)",
        "bg": "forge_amber",
        "dur": 34.0,
        "beats": [
            (0.4, 13.6, "Os motores a vapor são máquinas simples, menos elegantes que os autómatos do século anterior. Mas alimentados a calor são incansáveis.\nPara perceber a eficiência dos motores, o filho de Lazare, Sadi Carnot, estuda o calor e o vapor."),
            (13.8, 22.8, "Percebe que as perdas de um motor — o calor que não gera trabalho — não são só atrito e perda mecânica."),
            (23.0, 34.0, "Concebe um motor teórico, ideal, e conclui que até nesse a eficiência tem limite: não depende do calor absoluto, mas do fluxo entre quente e frio."),
        ],
        "footers": [
            (0.0, 7.0, "Sadi Carnot, Louis-Léopold Boilly (1813) · assinatura (PD)"),
            (7.0, 13.8, "Sadi Carnot, Réflexions sur la puissance motrice du feu (1824 · PD)"),
            (13.8, 22.8, "Sadi Carnot, Réflexions... (1824, p. 38 · PD)"),
            (22.8, 34.0, "Émile Clapeyron, representação gráfica do ciclo de Carnot (1834 / 1837 · PD)"),
        ],
    },
    {
        "id": "SC15_leis",
        "num": 15,
        "title": "Calor, Trabalho e Entropia (séc. XIX)",
        "bg": "cooling_slate",
        "dur": 36.0,
        "beats": [
            (0.4, 9.6, "Joule funda a conservação de energia, e a equivalência de calor e trabalho — é a 1.ª lei da termodinâmica."),
            (9.8, 21.0, "A partir do trabalho de Carnot, Clausius dá nome à Entropia, e formula a 2.ª lei da termodinâmica: todas as transformações aumentam a entropia do universo."),
            (21.2, 36.0, "Clausius e Kelvin extrapolam do laboratório para o cosmos: é o aumento de entropia que regula tudo o que acontece.\nEspeculam a ideia de morte térmica do universo — quando tudo estiver à mesma temperatura, já nada pode acontecer. Imaginam formas de reiniciar o ciclo."),
        ],
        "footers": [
            (0.0, 9.8, "Aparelho de James Prescott Joule (1843 / 1869 · PD)"),
            (9.8, 21.2, "Rudolf Clausius, Annalen der Physik, Band CXXV, p. 400 (1865 · PD)"),
            (21.2, 28.4, "William Thomson (Lord Kelvin), Dissipation of Mechanical Energy (1852, p. 304 · PD)"),
            (28.4, 36.0, "Lord Kelvin (1906 · PD)"),
        ],
    },
    {
        "id": "SC16_boltzmann",
        "num": 16,
        "title": "Boltzmann, Estatística (sécs. XIX e XX)",
        "bg": "indigo_phase",
        "dur": 24.0,
        "beats": [
            (0.4, 11.8, "No fim do séc. XIX, Boltzmann dá um sentido estatístico e microscópico à irreversibilidade das coisas:"),
            (12.0, 24.0, "A entropia é o número de microestados compatíveis com o macroscópico, e os estados no equilíbrio são os mais prováveis."),
        ],
        "footers": [
            (0.0, 12.0, "Simulação em tempo real: 240 discos elásticos Maxwell–Boltzmann e S(t) = k log W(t)"),
            (12.0, 24.0, "Ludwig Boltzmann (1902 · PD) · Vorlesungen über Gastheorie (1896, p. 115 · PD)"),
        ],
    },
    {
        "id": "SC17_sec20",
        "num": 17,
        "title": "Revoluções tecnológicas do séc. XX",
        "bg": "indigo_electric",
        "dur": 22.0,
        "beats": [
            (0.4, 10.6, "A física do séc. XIX explode no séc. XX em teoria e aplicações: química, electricidade e electrónica abrem possibilidades no grande e no pequeno."),
            (10.8, 22.0, "As tecnologias e ciências de diferentes ramos conjugam-se e propulsionam avanços em conjunto.\nTemos instrumentos e estações no espaço, e manipulamos átomos — e funcionamos em frações de segundo."),
        ],
        "footers": [
            (0.0, 7.6, "5.ª Conferência de Solvay, Bruxelas (1927 · PD)"),
            (7.6, 15.0, "ENIAC, Ballistic Research Laboratory (~1947 · CC BY-SA 3.0)"),
            (15.0, 22.0, "Primeiro transístor de contacto por pontos, Bell Labs (1947 · CC BY-SA 4.0)"),
        ],
    },
    {
        "id": "SC18_informacao",
        "num": 18,
        "title": "Informação (sécs. XX e XXI)",
        "bg": "lattice_blue",
        "dur": 33.0,
        "beats": [
            (0.4, 14.4, "Com os computadores e a internet, os humanos parecem ter conquistado o espaço e o tempo.\nShannon arranca as bases matemáticas desta era, com a teoria da informação, que dá uma unidade à informação, e baliza os limites da compressão. Turing e outros formalizam a computação."),
            (14.6, 23.6, "A cada momento é possível ouvir som e ver imagem de outros pontos no espaço e no tempo."),
            (23.8, 33.0, "Landauer determina que apagar 1 bit tem um custo mínimo, o que dá à computação um limite físico."),
        ],
        "footers": [
            (0.0, 14.6, "Claude Shannon (CC BY-SA 2.0) · Alan Turing (1928 · PD)"),
            (14.6, 19.2, "Satélite Telstar 1 (NASA · 1962 · PD)"),
            (19.2, 23.8, "Mapa geográfico da ARPANET, maio de 1977 (BBN / DARPA · PD)"),
            (23.8, 33.0, "Diagrama vectorial: limite de Landauer (kT ln 2 por bit apagado)"),
        ],
    },
    {
        "id": "SC19_inteligencia",
        "num": 19,
        "title": "Inteligência (séc. XXI)",
        "bg": "lattice_violet",
        "dur": 22.5,
        "beats": [
            (0.4, 8.4, "No séc. XXI, os modelos de linguagem refletem e reproduzem a estrutura do pensamento."),
            (8.6, 13.8, "Séculos de ideias correm em instantes."),
            (14.0, 22.5, "As máquinas passam a produzir ideias, até agora exclusivas dos humanos — identitárias.\nDe muitas formas mais ricas, de muitas outras formas mais pobres."),
        ],
        "footers": [
            (0.0, 14.0, "Animação vectorial: rede de atenção e sinal de relógio de CPU"),
            (14.0, 22.5, "Autómato Escritor de Pierre Jaquet-Droz (c. 1770 · CC BY-SA 4.0)"),
        ],
    },
    {
        "id": "SC20_fecho",
        "num": 20,
        "title": "Inteligência, Identidade e Limites (séc. XXI)",
        "bg": "horizon_dusk",
        "dur": 32.5,
        "beats": [
            (0.4, 13.4, "Mas estamos, como no início do vapor, sem perceber o fenómeno da inteligência e os seus limites.\nDepois de nos substituírem na força, na precisão e — pelo menos em parte — nas ideias, o que sobra de identitário aos humanos?"),
            (13.6, 19.8, "Conseguimos conviver com as máquinas, sem nos desinteressarmos de nós?"),
            (20.0, 26.2, "Conseguimos defender um lugar e um tempo para nós, com as máquinas e com os outros?"),
            (26.4, 32.5, "Conseguimos continuar a ter interesse e gosto pela natureza, pelas máquinas e por nós?"),
        ],
        "footers": [
            (0.0, 13.6, "Horizonte atmosférico (Skia GPU)"),
        ],
    },
    {
        "id": "SC21_outro",
        "num": 21,
        "title": "",
        "bg": "horizon_dusk",
        "dur": 16.0,
        "footers": [],
    },
]

# Referências em scrolling no ecrã de saída (SC21)
OUTRO_REFS = [
    "— TEXTOS CONSULTADOS E REFERÊNCIAS PRINCIPAIS —",
    "Stephen Wolfram · «How Did We Get Here? The Tangled History of the Second Law of Thermodynamics» (2023)",
    "Patrícia F. N. Faísca, Ana Nunes & Margarida Cruz · «A Concise Introduction to Thermodynamics for Physicists» (CRC Press, 2022)",
    "Peter Atkins · «The Laws of Thermodynamics: A Very Short Introduction» / «Four Laws That Drive the Universe» (Oxford Univ. Press)",
    "Jim Al-Khalili · «Order and Disorder — Ep. 1: Energy» (Documentário BBC, 2012)",
    "",
    "— OBRAS HISTÓRICAS E FONTES CITADAS NA APRESENTAÇÃO —",
    "Isaac Newton · «Philosophiæ Naturalis Principia Mathematica» (1687)  ·  Joan Blaeu · «Atlas Maior» (1664)  ·  A. Cellarius · «Harmonia Macrocosmica» (1660)",
    "Robert Hooke · «Micrographia» (1665)  ·  Maria Sibylla Merian · «Metamorphosis insectorum Surinamensium» (1705)  ·  Leonardo da Vinci · «Homem de Vitrúvio» (~1490)",
    "Julien Offray de La Mettrie · «L'Homme Machine» (1748)  ·  B. S. Albinus · «Tabulae sceleti et musculorum» (1747)  ·  William Paley · «Natural Theology» (1802)",
    "Lazare Carnot · «Principes fondamentaux de l'équilibre et du mouvement» (1803, p. 255)  ·  Sadi Carnot · «Réflexions sur la puissance motrice du feu» (1824, p. 38)",
    "Émile Clapeyron · «Mémoire sur la puissance motrice de la chaleur» (1834 / Taylor's Scientific Memoirs 1837)",
    "James Prescott Joule · «On the Mechanical Equivalent of Heat» (1843 / 1850)  ·  William Thomson (Lord Kelvin) · «Dissipation of Mechanical Energy» (1852, p. 304)",
    "Rudolf Clausius · «Über verschiedene für die Anwendung bequeme Formen...» (Annalen der Physik, 1865, p. 400)",
    "Ludwig Boltzmann · «Vorlesungen über Gastheorie» (1896, p. 115)  ·  Louis Figuier · «L'Homme primitif» (1870)  ·  Ernst Haeckel · «Kunstformen der Natur» (1904)",
    "Claude E. Shannon · «A Mathematical Theory of Communication» (1948)  ·  Alan Turing (1936)  ·  Rolf Landauer · «Irreversibility and Heat Generation» (1961)",
]


def build_timeline() -> tuple[list[dict], float]:
    """Devolve lista de cenas com t0/t1 absolutos e duração total da demo (480.0 s = 8m 00s)."""
    cur = 0.0
    out = []
    for sc in SCENES:
        item = dict(sc)
        item["start"] = cur
        item["end"] = cur + sc["dur"]
        out.append(item)
        cur = item["end"]
    return out, cur
