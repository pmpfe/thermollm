# MISSÃO
Atua como produtor/realizador-assistente autónomo. Constrói uma demo de vídeo-ensaio de ≤5:00 minutos, em português europeu, que sirva dois fins:
(A) demo/video de  máx. 5 min, para mostra de arte audio/video demoscene
(B) trabalho da UC Termodinâmica e Teoria Cinética (FCUL, LEBB), com breve explicação dos conceitos termodinâmicos. O enunciado pede transferência da compreensão para outros contextos, criatividade e comunicação.

Executa estas direções, propõe e documenta. Pára e pergunta-me só nos checkpoints marcados [CHECKPOINT].

# TESE central
Paralelo entre a revolução científica/técnica da mecânica e do calor (séc. XVIII–XIX) e a revolução contemporânea da IA/LLM.
Padrão: contacto com máquinas reais → abstração de princípios gerais (Lazare e Sadi Carnot, Clapeyron) → leis universais (Kelvin, Clausius) → consequências práticas (eficiência dos motores) e cósmicas (seta do tempo, morte térmica). A IA contemporânea aguarda talvez o seu equivalente: um modelo abstrato das possibilidades e dos limites. O vídeo termina em ABERTO, como teaser, sem prometer respostas.
Foco: ~85% termodinâmica e o seu imaginário; ≤10% IA, muito sumária; o resto é o teaser.
Inspiração: o artigo de Stephen Wolfram "How Did We Get Here? The Tangled History of the Second Law of Thermodynamics" (2023). Lê-o inteiro, usa-o para a estrutura histórica e para o método visual (fac-símiles, retratos, assinaturas), mas NÃO copies texto nem imagens dele. Vai às fontes primárias. A obra tem de ser original.

# TOM E ESTILO
- Sóbrio, curioso, rigoroso. Sem sensacionalismo, sem "revolução", "mudou tudo" ou "imagine um mundo", sem música épica genérica.
- Frases curtas. Narração esparsa (≤380 palavras no total, com pausas). Deixa as imagens respirar.
- Acessível a um público de demoscene: NÃO explicar o ciclo de Carnot em detalhe técnico. Só a ideia: calor passa de quente para frio, produz-se trabalho, nunca se aproveita tudo, e o limite não depende do material nem do engenho.
- Estética: papel envelhecido, gravuras, tipografia de época, contrastada com pontuais sequências de shader/partículas limpas, minimalistas. Paleta restrita (ex.: sépia/marfim + um acento).
- Distingue visualmente FACTO histórico de ESPECULAÇÃO/INTERPRETAÇÃO: usa um marcador gráfico discreto (ex.: texto em itálico com "talvez…", ou um ícone) sempre que algo for hipótese.

# REGRAS DE IA
- TTS permitido (voz PT-PT natural, ritmo lento; testa 2–3 vozes e propõe-me as melhores, com amostras).
- Animações geradas só se SIMPLES e EXATAS: poucas, curtas, programáticas (GLSL/canvas/Python), sem física complexa. Ex.: gás de partículas a misturar-se (entropia crescente) e uma curva fechada P–V a ser percorrida. Nada que exija validação física pesada. Se uma animação não for verificavelmente correta, não a uses.
- PREFERE material já existente: clips e animações de domínio público ou com licença livre (Wikimedia Commons, Internet Archive, Prelinger Archives, arquivos de museus, etc.) e imagens dos documentos originais.
- Imagens geradas por IA: evitar. Se alguma for imprescindível, regista-a e identifica-a no .txt.
- NÃO inventes citações, datas, URLs ou fontes. Todo o facto leva fonte. Se não confirmares, marca [NÃO CONFIRMADO] e pergunta-me.

# FONTES VISUAIS A PROCURAR (por ordem de preferência: facsímile > retrato > clip)
Para cada pessoa: retrato (domínio público), ASSINATURA (autógrafo; Wikimedia Commons/arquivos) e datas nascimento–morte por baixo. Guarda a licença, o autor e a URL de cada ficheiro em assets/ATTRIBUTION.csv.
Pessoas [VERIFICAR todas as datas]:
- Lazare Carnot (1753–1823)
- Sadi Carnot (1796–1832)
- Émile Clapeyron (1799–1864)
- James Watt (1736–1819) [apoio]
- Joule (1818–1889)
- William Thomson/Lord Kelvin (1824–1907)
- Rudolf Clausius (1822–1888)
- Boltzmann (1844–1906) [só cena do cosmos, breve]
Autómatos e imaginário: Vaucanson (pato digeridor, c. 1739), autómatos Jaquet-Droz (c. 1770), La Mettrie "L'Homme machine" (1747), a metáfora do relojoeiro (Paley, 1802) [VERIFICAR todos]. Procura gravuras e fotografias de domínio público. (podes sugerir outros).
Documentos originais a procurar em fac-símile (Gallica/BnF, Internet Archive, Biodiversity-style repositórios científicos, Wikisource) (podes sugerir outros):
- S. Carnot, "Réflexions sur la puissance motrice du feu" (1824)
- L. Carnot, "Essai sur les machines en général" (1783) / "Principes fondamentaux de l'équilibre et du mouvement" (1803)
- Clapeyron (1834), figura do diagrama fechado
- Clausius (1850 e 1865: frase final sobre a energia e a entropia do mundo)
- W. Thomson (1852), "On a Universal Tendency in Nature to the Dissipation of Mechanical Energy"
Para cada documento: recorta 1–2 frases impactantes (original) com uma moldura/destaque e, por baixo, tradução PT-PT própria (sê fiel e indica que é tua tradução). Máx. ~15 palavras de original por recorte, e só obras em domínio público.

# STORYBOARD (tempos alvo; ajusta-os, mas mantém-te em ≤5:00)
0. [0:00–0:15] Abertura. Em poucos segundos: Big-bang, formação de galáxias, sistema solar, terra. Um relógio que marca o tempo em anos, e rapidamente se desloca, desacelerando, do início do big bang até à revolução francesa. Zoom para a europa, guilhotina cai em paris, navios percorrem o mundo.
1. [0:15–1:05] IMAGINÁRIO DOS AUTÓMATOS. Gravuras de autómatos (Vaucanson, Jaquet-Droz). Se uma máquina imita a vida, o que é a vida? E quem é o "relojoeiro"? Contexto do séc. XVIII: a máquina como espelho do homem e de Deus. Aqui entra uma ESPECULAÇÃO marcada: o que Lazare Carnot, engenheiro e revolucionário, poderia ter pensado. Baseia-te apenas no que ele escreveu e no contexto. Assinala o que é inferência.
2. [1:05–1:50] A EXPERIÊNCIA. O motor a vapor, Watt, as fábricas. A prática vinha à frente da teoria. Facsímile da introdução de S. Carnot (1824) sobre a importância do vapor.
3. [1:50–2:45] A ABSTRAÇÃO. De Lazare a Sadi: já não perguntar como é feita a máquina, mas qual é o limite de qualquer máquina. Clapeyron desenha o ciclo (visual simples: uma curva fechada a ser percorrida, SEM equações). Ponto-chave: o resultado resistiu a uma teoria errada do calor (o calórico), porque descrevia a estrutura e não o mecanismo [VERIFICAR com fontes/Wolfram]. Retratos + assinaturas.
4. [2:45–3:30] AS LEIS. Joule, Thomson, Clausius, em ritmo de galeria rápida (retrato + assinatura + datas + uma frase). Nasce a palavra "entropia" (Clausius, 1865). Facsímile da frase final de Clausius.
5. [3:30–4:10] O COSMOS. Thomson 1852 (dissipação), a ideia de um universo com início e fim. Shader curto de partículas (gás que se mistura, nunca "desmistura") com legenda mínima. Uma linha sobre Boltzmann (visão estatística). Sem equações em ecrã, exceto no máximo S = k log W em facsímile/lápide.
6. [4:10–5:00] TEASER (aberto, sem tese).
Primeiro recapitula, em linguagem não técnica, três propriedades que o público já viu:
(i) nenhuma máquina real devolve tudo o que recebe; há sempre perda e desordem;
(ii) o limite não depende do material nem do engenho: é universal;
(iii) foi descoberto olhando para máquinas, não para a natureza do calor.
Depois, 3 perguntas curtas, uma a uma:
- "Que perdas inevitáveis tem uma máquina que pensa?" (ancora, só como referência de rodapé, em Landauer 1961 [VERIFICAR]: apagar informação tem custo energético mínimo.)
- "Há um limite que valha para qualquer mecanismo, neurónios ou silício?"
- ÂNGULO INFODINÂMICO, em tom aberto e honesto: e se informação e física forem a mesma coisa vista de dois lados? Menciona, sem afirmar, linhas como "it from bit" (Wheeler, 1990), a ligação entre entropia e informação (Shannon, Jaynes, Landauer) e propostas recentes e CONTESTADAS (p. ex. a "segunda lei da infodinâmica", Vopson [VERIFICAR e declarar o seu estatuto de hipótese não consensual]). Pergunta final, rascunho: "E se o universo, ao construir-se, também for o modo de ele se conhecer?" Marca-a como especulação.
Fecho: o logótipo da UC (se existir) e uma linha: "Falta o Carnot desta máquina."

# NARRAÇÃO (rascunho PT-PT; tu revês, encurtas e afinas; mantém ≤380 palavras)
Cena 1: "No século dezoito, construíam-se pessoas de engrenagens. Escreviam, tocavam, digeriam. Se uma máquina imita a vida, o que é a vida? E quem montou a nossa?"
Cena 2: "Entretanto, uma máquina menos elegante mudava o mundo. O vapor chegou antes de alguém saber explicá-lo."
Cena 3: "Sadi Carnot fez uma pergunta diferente: não como se faz um bom motor, mas quanto pode render qualquer motor. A resposta não dependia do material, nem do engenho. Dependia só da diferença entre o quente e o frio."
Cena 4: "Outros deram-lhe nome e rigor. Chamaram-lhe entropia: aquilo que, num processo real, nunca volta atrás."
Cena 5: "Se vale para um motor, vale para tudo o que muda. Vale para as estrelas. Vale para o universo, que tem um sentido e talvez um fim."
Cena 6: "Uma máquina real perde sempre. O limite não escolhe mecanismos. E nasceu de olhar para máquinas, não de adivinhar a natureza. Hoje temos máquinas que escrevem. Quais são as suas perdas? Qual é o seu limite? E se informação e matéria forem a mesma coisa vista de dois lados?"
(O agente pode propor melhorias, mas não aumentar o volume de texto.)

# ENTREGAS
1. research/ — fichas por pessoa/documento, com fontes, datas verificadas e estado [CONFIRMADO/NÃO CONFIRMADO].
2. assets/ — imagens, clips e recortes, com ATTRIBUTION.csv (ficheiro, autor, licença, URL, data de acesso).
3. script/ — guião final com tempos, narração, legendas, notas de cena e o que é facto vs especulação.
4. build/ — projeto reproduzível (ex.: Python + ffmpeg + MoviePy ou Blender/Manim; GLSL/Three.js para os 1–2 shaders), com um único comando para renderizar. 1080p, 25 fps, áudio normalizado.
5. deliver/inercia/ — vídeo final + info.txt (título, autor, categoria, ferramentas incl. IA e para quê, bibliografia, licenças).
6. deliver/uc/ — CONTO (≤2 páginas, PDF) cujo texto alimenta a narração (ou vice-versa) + opcionalmente LOGÓTIPO em SVG com explicação de ≤150 palavras.
7. QA.md — lista de afirmações factuais, fonte, estado.

# PROCESSO E CHECKPOINTS
Fase 1 Pesquisa e verificação → [CHECKPOINT 1: mostra-me a lista de materiais e o que não conseguiste confirmar].
Fase 2 Guião + storyboard + amostras de voz → [CHECKPOINT 2].
Fase 3 Montagem v0 (animático com assets provisórios) → [CHECKPOINT 3].
Fase 4 Polimento: shaders, tipografia, mistura de som → [CHECKPOINT 4].
Fase 5 Entrega e QA final.
A cada iteração: regista no CHANGELOG.md o que mudou e porquê; mantém a versão anterior; aplica só as minhas alterações pedidas e explica qualquer desvio. O diretor revê em segmentos de 30 segundos.

# RESTRIÇÕES FINAIS
- Prazo: o evento é em 4–6 dez 2026; trabalha para uma versão entregável até ao CHECKPOINT 3 (reserva dois dias de margem).
- Ambiente local limitado em CPU: nada de simulações pesadas; shaders ≤ 20 s no total.
- Direitos: só material de domínio público ou com licença que permita a reutilização e a atribuição exigida; regista tudo.
- Se uma instrução minha colidir com uma regra do Inércia, avisa-me.