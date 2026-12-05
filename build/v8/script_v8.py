"""Guião, temporização e coreografia progressiva v8 — «Conquistar o tempo»."""

from __future__ import annotations

# Sequência fiel aos 21 slides revistos de "Conquistar o tempo".
# Temporização calibrada para leitura confortável (~140 wpm) com pausa visual para contemplar imagens.
SCENES = [
    {
        "id": "SC01_intro",
        "num": 1,
        "title": "Conquistar o tempo",
        "bg": "primordial",
        "dur": 9.5,
        "footer": "",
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
        "footer": "WMAP (NASA · PD) · Nebulosa Carina (NASA/ESA · PD) · Apollo 17 (NASA · PD)",
    },
    {
        "id": "SC03_vida",
        "num": 3,
        "title": "Vida",
        "bg": "primordial_bio",
        "dur": 20.0,
        "beats": [
            (0.4, 9.6, "Sabemos que passou muito tempo até o universo produzir Vida:"),
            (9.8, 20.0, "plantas, animais e humanos."),
        ],
        "footer": "Morfogénese contínua (Procariota → Eucariota → Organismos → Homem) · Haeckel (1904 · PD)",
    },
    {
        "id": "SC04_natureza",
        "num": 4,
        "title": "Homens e Natureza",
        "bg": "earth_ochre",
        "dur": 19.0,
        "beats": [
            (0.4, 7.6, "Para sobreviver, espantados de chegar, usámos a natureza."),
            (7.8, 19.0, "Servimo-nos do fogo quando precisamos de calor, de pedras e paus para nos proteger e alimentar, caçando, cultivando."),
        ],
        "footer": "Louis Figuier, L'Homme primitif (1870 · PD) · Biface acheulense, MHNT (CC BY-SA 4.0)",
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
        "footer": "Lascaux (PD) · Plimpton 322 (PD) · Euclides P.Oxy. I 29 (PD) · Anticítera (CC BY 2.5)",
    },
    {
        "id": "SC06_arquitectura",
        "num": 6,
        "title": "Tecnologia, Arquitectura, Civilização",
        "bg": "earth_stone",
        "dur": 21.5,
        "beats": [
            (0.4, 9.4, "Começámos a perceber melhor a natureza, e o próprio humano."),
            (9.6, 21.5, "E com isso fomos desenvolvendo cada vez mais capacidade de transformar o mundo em função do que pensamos."),
        ],
        "footer": "Stonehenge (CC BY-SA 4.0) · Pont du Gard (CC BY-SA 3.0) · Villard ~1230 (PD) · Batalha (CC BY-SA 3.0) · Praga 1410 (CC BY-SA 4.0)",
    },
    {
        "id": "SC07_newton",
        "num": 7,
        "title": "A revolução mecânica (séc. XVII)",
        "bg": "prussian",
        "dur": 21.0,
        "beats": [
            (0.4, 9.8, "No século XVII, desenvolve-se e consolida-se a mecânica newtoniana.\nOs humanos já navegavam o planeta todo."),
            (10.0, 21.0, "Passaram a transcendê-lo: uma mesma lei matemática conduz os fenómenos da terra e do céu."),
        ],
        "footer": "Navio Rijksmuseum (CC0) · Blaeu 1664 (PD) · Cellarius 1660 (PD) · Newton, Principia 1687 (CC0)",
    },
    {
        "id": "SC08_instrumentos",
        "num": 8,
        "title": "Os instrumentos (sécs. XVII, XVIII)",
        "bg": "prussian",
        "dur": 19.0,
        "beats": [
            (0.4, 9.0, "Os instrumentos ampliam a navegação e a medição, revelam mundos novos."),
            (9.2, 19.0, "Passamos a conseguir ver o que é grande e distante, e o que é minúsculo e interior."),
        ],
        "footer": "Telescópio Herschel 1789 (Wellcome · CC BY 4.0) · Hooke, Micrographia 1665 (PD) · Merian 1705 (PD)",
    },
    {
        "id": "SC09_tempo",
        "num": 9,
        "title": "O tempo (sécs. XVII, XVIII)",
        "bg": "prussian_clock",
        "dur": 18.0,
        "beats": [
            (0.4, 8.8, "O tempo, em especial, passa a ser medido com precisão."),
            (9.0, 18.0, "Os relógios passam a organizar o trabalho e a vida urbana."),
        ],
        "footer": "Cronómetro Harrison (CC BY-SA 4.0) · Relógio Estocolmo 1760s (CC0) · Gros-Horloge, Rouen (CC BY-SA 3.0)",
    },
    {
        "id": "SC10_trabalho",
        "num": 10,
        "title": "As máquinas e o trabalho (séc. XVIII)",
        "bg": "bronze_draft",
        "dur": 21.0,
        "beats": [
            (0.4, 9.4, "As máquinas dominam a agricultura e a fiação, numa primeira revolução industrial."),
            (9.6, 21.0, "O trabalho mecânico supera o braçal, na força bruta e na precisão. O homem tem cada vez mais poder sobre a natureza."),
        ],
        "footer": "Spinning Jenny (CC BY-SA 3.0) · Semeadora Jethro Tull 1762 (PD) · Encyclopédie Moinho (PD) · Soho Manufactory (PD)",
    },
    {
        "id": "SC11_homem_maquina",
        "num": 11,
        "title": "As máquinas e o homem (séc. XVIII)",
        "bg": "prussian_clock",
        "dur": 27.0,
        "beats": [
            (0.4, 8.8, "Os autómatos sofisticados escrevem e desenham.\n[autómato escritor de Jaquet-Droz]"),
            (9.0, 18.2, "Os anatomistas decompõem os homens, e vão compreendendo os mecanismos do corpo. La Mettrie vê o corpo como máquina."),
            (18.4, 27.0, "Que diferença há afinal entre homens e máquinas?\nPaley propõe que o homem é um relógio, Deus o relojoeiro."),
        ],
        "footer": "Jaquet-Droz (CC BY-SA 4.0) · Albinus 1747 (CC BY 4.0) · La Mettrie (CC0) · Paley 1802 (PD)",
    },
    {
        "id": "SC12_vapor",
        "num": 12,
        "title": "O Vapor (sécs. XVIII e XIX)",
        "bg": "forge_amber",
        "dur": 19.5,
        "beats": [
            (0.4, 8.8, "À força extraída dos ventos e dos rios, junta-se a força do fogo."),
            (9.0, 19.5, "Entre pioneiros como Papin, Newcomen e James Watt, a máquina a vapor arranca a revolução industrial."),
        ],
        "footer": "Denis Papin 1689 (PD) · Motor de Newcomen, Beighton 1717 (PD) · James Watt, R. S. Lauder (PD)",
    },
    {
        "id": "SC13_lazare",
        "num": 13,
        "title": "Lazare Carnot (séc. XVIII)",
        "bg": "forge_iron",
        "dur": 26.0,
        "beats": [
            (0.4, 8.4, "Em França, Lazare Carnot reflete e escreve sobre as máquinas e o trabalho.\nVê que as máquinas não criam o trabalho, só o transformam."),
            (8.6, 16.4, "Na transformação há perdas: atrito e colisão das peças, que se desgastam."),
            (16.6, 26.0, "Por essas perdas, nenhuma máquina pode manter movimento perpétuo, e todas param.\nO tempo vence as máquinas, como as pessoas."),
        ],
        "footer": "Lazare Carnot, Boilly (PD) · Principes fondamentaux de l'équilibre et du mouvement (1803 · PD)",
    },
    {
        "id": "SC14_sadi",
        "num": 14,
        "title": "Sadi Carnot (sécs. XVIII e XIX)",
        "bg": "forge_amber",
        "dur": 29.0,
        "beats": [
            (0.4, 10.6, "Os motores a vapor são máquinas simples, menos elegantes que os autómatos do século anterior. Mas alimentados a calor são incansáveis.\nPara perceber a eficiência dos motores, o filho de Lazare, Sadi Carnot, estuda o calor e o vapor."),
            (10.8, 19.4, "Percebe que as perdas de um motor — o calor que não gera trabalho — não são só atrito e perda mecânica."),
            (19.6, 29.0, "Concebe um motor teórico, ideal, e conclui que até nesse a eficiência tem limite: não depende do calor absoluto, mas do fluxo entre quente e frio."),
        ],
        "footer": "Sadi Carnot, Boilly 1813 (PD) · Réflexions sur la puissance motrice du feu (1824 · PD)",
    },
    {
        "id": "SC15_leis",
        "num": 15,
        "title": "Calor, Trabalho e Entropia (séc. XIX)",
        "bg": "cooling_slate",
        "dur": 31.0,
        "beats": [
            (0.4, 8.8, "Joule funda a conservação de energia, e a equivalência de calor e trabalho — é a 1.ª lei da termodinâmica."),
            (9.0, 18.8, "A partir do trabalho de Carnot, Clausius dá nome à Entropia, e formula a 2.ª lei da termodinâmica: todas as transformações aumentam a entropia do universo."),
            (19.0, 31.0, "Clausius e Kelvin extrapolam do laboratório para o cosmos: é o aumento de entropia que regula tudo o que acontece.\nEspeculam a ideia de morte térmica do universo — quando tudo estiver à mesma temperatura, já nada pode acontecer. Imaginam formas de reiniciar o ciclo."),
        ],
        "footer": "Joule 1869 (PD) · Clausius 1865 p. 400 (PD) · Thomson 1852 p. 304 (PD) · Lord Kelvin 1906 (PD)",
    },
    {
        "id": "SC16_boltzmann",
        "num": 16,
        "title": "Boltzmann, Estatística (sécs. XIX e XX)",
        "bg": "indigo_phase",
        "dur": 24.0,
        "beats": [
            (0.4, 12.0, "No fim do séc. XIX, Boltzmann dá um sentido estatístico e microscópico à irreversibilidade das coisas:"),
            (12.2, 24.0, "a entropia é o número de microestados compatíveis com o macroscópico, e os estados no equilíbrio são os mais prováveis."),
        ],
        "footer": "Simulação Maxwell–Boltzmann (240 discos elásticos) · Foto 1902 (PD-US) · Gastheorie 1896 p. 115 (PD) · S = k log W (Planck)",
    },
    {
        "id": "SC17_sec20",
        "num": 17,
        "title": "Revoluções tecnológicas do séc. XX",
        "bg": "indigo_electric",
        "dur": 20.5,
        "beats": [
            (0.4, 9.8, "A física do séc. XIX explode no séc. XX em teoria e aplicações: química, electricidade e electrónica abrem possibilidades no grande e no pequeno."),
            (10.0, 20.5, "As tecnologias e ciências de diferentes ramos conjugam-se e propulsionam avanços em conjunto.\nTemos instrumentos e estações no espaço, e manipulamos átomos."),
        ],
        "footer": "Solvay 1927 (PD) · ENIAC ~1947 (CC BY-SA 3.0) · Transístor Bell Labs 1947 (CC BY-SA 4.0)",
    },
    {
        "id": "SC18_informacao",
        "num": 18,
        "title": "Informação (sécs. XX e XXI)",
        "bg": "lattice_blue",
        "dur": 27.5,
        "beats": [
            (0.4, 11.4, "Com os computadores e a internet, os humanos parecem ter conquistado o espaço e o tempo.\nShannon arranca as bases matemáticas desta era, com a teoria da informação, que dá uma unidade à informação, e baliza os limites da compressão. Turing e outros formalizam a computação."),
            (11.6, 19.4, "A cada momento é possível ouvir som e ver imagem de outros pontos no espaço e no tempo."),
            (19.6, 27.5, "Landauer determina que apagar 1 bit tem um custo mínimo, o que dá à computação um limite físico."),
        ],
        "footer": "Shannon (CC BY-SA 2.0) · Turing (PD) · Telstar 1 (NASA · PD) · ARPANET 1977 (PD) · Landauer limit",
    },
    {
        "id": "SC19_inteligencia",
        "num": 19,
        "title": "Inteligência (séc. XXI)",
        "bg": "lattice_violet",
        "dur": 21.0,
        "beats": [
            (0.4, 9.8, "No séc. XXI, os modelos de linguagem refletem e reproduzem a estrutura do pensamento."),
            (10.0, 21.0, "As máquinas passam a produzir ideias, até agora exclusivas dos humanos — identitárias.\nDe muitas formas mais ricas, de muitas outras formas mais pobres."),
        ],
        "footer": "Escritor de Jaquet-Droz (CC BY-SA 4.0)",
    },
    {
        "id": "SC20_fecho",
        "num": 20,
        "title": "Inteligência, Identidade e Limites (séc. XXI)",
        "bg": "horizon_dusk",
        "dur": 28.5,
        "beats": [
            (0.4, 11.2, "Mas estamos, como no início do vapor, sem perceber o fenómeno da inteligência e os seus limites.\nDepois de nos substituírem na força, na precisão e — pelo menos em parte — nas ideias, o que sobra de identitário aos humanos?"),
            (11.4, 17.0, "Conseguimos conviver com as máquinas, sem nos desinteressarmos de nós?"),
            (17.2, 22.8, "Conseguimos defender um lugar para nós, com as máquinas e com os outros?"),
            (23.0, 28.5, "Conseguimos continuar a ter interesse e gosto pela natureza, pelas máquinas e por nós?"),
        ],
        "footer": "",
    },
    {
        "id": "SC21_outro",
        "num": 21,
        "title": "",
        "bg": "horizon_dusk",
        "dur": 12.0,
        "footer": "",
    },
]


def build_timeline() -> tuple[list[dict], float]:
    """Devolve lista de cenas com t0/t1 absolutos e duração total da demo."""
    cur = 0.0
    out = []
    for sc in SCENES:
        item = dict(sc)
        item["start"] = cur
        item["end"] = cur + sc["dur"]
        out.append(item)
        cur = item["end"]
    return out, cur
