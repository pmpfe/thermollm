"""Timeline, narração e atribuições para TermoLLM v7 — «O Limite e a Seta».

Ensaio audiovisual (240,0 s, 1080p25) para demoscene (Inércia 2026 · TEMPO) e
UC Termodinâmica e Teoria Cinética (FCUL/LEBB). Português europeu (PT-PT).
Factos, datas e citações verificados contra QA.md e assets/ATTRIBUTION.csv.
"""

TOTAL = 240.0
FPS = 25
W, H = 1920, 1080

# Falas: (id, start_s, text, spec, no_sub)
# spec=True -> itálico + marcador ◇ (interpretação / especulação)
# no_sub=True -> suprime legenda falada quando o mesmo texto já está em destaque
LINES = [
    ("L01", 4.0, "Havia o tempo antes de qualquer máquina.", False, False),
    ("L02", 9.5, "Depois, aprendemos a medi-lo — e a tentar imitá-lo.", False, False),
    ("L03", 15.5, "Entre a revolução e o comércio, o engenho virou espelho da vida.", True, False),

    ("L04", 22.5, "No século dezoito, construíam-se pessoas de engrenagens.", False, False),
    ("L05", 27.5, "O pato de Vaucanson parecia digerir; era teatro mecânico.", False, False),
    ("L06", 33.0, "O Escritor de Jaquet-Droz escrevia com cames: um programa gravado em metal.", False, False),
    ("L07", 43.5, "La Mettrie via o corpo como máquina; Paley via nela um relojoeiro.", False, False),
    ("L08", 51.0, "Se uma máquina imita a vida, o que a distingue de nós?", True, True),

    ("L09", 56.8, "Entretanto, uma máquina sem elegância mudava o mundo.", False, False),
    ("L10", 62.0, "Watt aperfeiçoou o vapor antes de haver teoria que o explicasse.", False, False),
    ("L11", 67.8, "Lazare Carnot notou que os choques desperdiçam força viva.", False, False),
    ("L12", 73.0, "Talvez tenha procurado no vapor o mesmo limite.", True, False),
    ("L13", 78.0, "Em 1824, Sadi Carnot colocou a pergunta decisiva.", False, False),

    ("L14", 84.8, "«A potência motriz do calor é independente dos agentes empregados para a realizar.»", False, True),
    ("L15", 92.0, "Não perguntava como fazer um bom motor, mas qual o tecto de todos.", False, False),
    ("L16", 98.0, "O limite não escolhe metal nem engenho: só depende das temperaturas.", False, False),
    ("L17", 104.5, "Do quente ao frio, nem toda a energia se converte em trabalho.", False, False),
    ("L18", 110.5, "Clapeyron desenhou esse limite como uma curva fechada.", False, False),
    ("L19", 116.5, "O calórico estava errado; a estrutura do ciclo sobreviveu.", True, False),

    ("L20", 122.5, "Joule provou que calor e trabalho têm uma relação constante.", False, False),
    ("L21", 128.5, "A energia conserva-se.", False, False),
    ("L22", 131.8, "Mas Thomson mostrou em 1852 que ela se dissipa e perde utilidade.", False, False),
    ("L23", 139.0, "Em 1865, Clausius deu-lhe um nome: entropia.", False, False),
    ("L24", 145.0, "«A energia do mundo é constante. A entropia do mundo tende para um máximo.»", False, True),
    ("L25", 152.5, "Um processo real tem direcção: dá uma seta ao tempo.", True, False),

    ("L26", 158.8, "Boltzmann explicou porquê: há muito mais modos misturados do que separados.", False, False),
    ("L27", 166.0, "A entropia não é mero caos: conta as configurações possíveis da matéria.", False, False),
    ("L28", 174.0, "Em 1896 escrevia que a distribuição resulta de uma simples contagem.", False, False),
    ("L29", 182.0, "Se vale para um gás, vale para as estrelas e para o universo.", True, False),
    ("L30", 187.5, "Um cosmos com sentido — e, por extrapolação, com um equilíbrio final.", True, False),

    ("L31", 192.5, "Nenhuma máquina devolve tudo o que recebe.", False, False),
    ("L32", 196.2, "O limite não escolhe materiais, e nasceu de observar máquinas reais.", False, False),
    ("L33", 204.2, "Landauer mostrou em 1961 que apagar um bit tem um custo energético mínimo.", False, False),
    ("L34", 211.0, "Hoje temos máquinas que escrevem e calculam.", False, False),
    ("L35", 215.5, "Haverá um limite universal para neurónios e silício?", True, True),
    ("L36", 221.0, "E se informação e física forem duas faces da mesma realidade?", True, True),
    ("L37", 227.5, "Talvez o universo, ao evoluir, seja o modo de se conhecer.", True, True),
    ("L38", 233.8, "Falta o Carnot da máquina que pensa.", True, True),
]

# Cenas contínuas (kind, start, end, trans_in, trans_dur)
SCENES = [
    {"id": "S00_title",     "start": 0.0,   "end": 3.5,   "trans": "cut",      "tdur": 0.0},
    {"id": "S01_cosmos_t0", "start": 3.5,   "end": 12.0,  "trans": "dissolve", "tdur": 0.9},
    {"id": "S02_clock1789", "start": 12.0,  "end": 22.0,  "trans": "dissolve", "tdur": 0.8},
    {"id": "S03_vaucanson", "start": 22.0,  "end": 32.0,  "trans": "paper",    "tdur": 0.7},
    {"id": "S04_jaquet",    "start": 32.0,  "end": 43.0,  "trans": "wipe",     "tdur": 0.7},
    {"id": "S05_lam_paley", "start": 43.0,  "end": 50.5,  "trans": "dissolve", "tdur": 0.65},
    {"id": "S06_hinge1",    "start": 50.5,  "end": 56.0,  "trans": "dissolve", "tdur": 0.65},
    {"id": "S07_watt",      "start": 56.0,  "end": 67.0,  "trans": "dissolve", "tdur": 0.8},
    {"id": "S08_lazare",    "start": 67.0,  "end": 76.5,  "trans": "paper",    "tdur": 0.65},
    {"id": "S09_sadi1824",  "start": 76.5,  "end": 84.0,  "trans": "dissolve", "tdur": 0.65},
    {"id": "S10_carnot_q",  "start": 84.0,  "end": 96.0,  "trans": "wipe",     "tdur": 0.65},
    {"id": "S11_heatflow",  "start": 96.0,  "end": 108.5, "trans": "dissolve", "tdur": 0.7},
    {"id": "S12_clapeyron", "start": 108.5, "end": 122.0, "trans": "dissolve", "tdur": 0.7},
    {"id": "S13_joule",     "start": 122.0, "end": 131.0, "trans": "paper",    "tdur": 0.65},
    {"id": "S14_thomson",   "start": 131.0, "end": 139.0, "trans": "wipe",     "tdur": 0.6},
    {"id": "S15_clausius",  "start": 139.0, "end": 158.0, "trans": "dissolve", "tdur": 0.7},
    {"id": "S16_gas2d",     "start": 158.0, "end": 173.5, "trans": "dissolve", "tdur": 0.8},
    {"id": "S17_boltzmann", "start": 173.5, "end": 182.0, "trans": "paper",    "tdur": 0.65},
    {"id": "S18_heatdeath", "start": 182.0, "end": 192.0, "trans": "dissolve", "tdur": 0.8},
    {"id": "S19_recap3",    "start": 192.0, "end": 203.5, "trans": "dissolve", "tdur": 0.7},
    {"id": "S20_landauer",  "start": 203.5, "end": 215.0, "trans": "dissolve", "tdur": 0.7},
    {"id": "S21_questions", "start": 215.0, "end": 227.5, "trans": "dissolve", "tdur": 0.75},
    {"id": "S22_closing",   "start": 227.5, "end": 240.0, "trans": "dissolve", "tdur": 0.8},
]
