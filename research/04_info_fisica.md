# 04 — Termodinâmica, informação e o teaser final

> Esta ficha serve o trabalho da UC e o guião. No vídeo, **sem equações** (excepto a lápide de Boltzmann). As equações ficam aqui e no conto.

---

## 1. O núcleo termodinâmico (o que o público vê)

### Primeira lei
A energia não se cria nem se destrói; transforma-se. Num ciclo completo, a variação de energia interna é nula: o calor recebido menos o trabalho realizado é zero (com sinal adequado).

### Segunda lei (formulações equivalentes)
- O calor passa espontaneamente do corpo quente para o frio, nunca ao contrário sem trabalho externo.
- Nenhuma máquina cíclica converte integralmente calor em trabalho.
- A entropia de um sistema isolado nunca diminui.

### Eficiência de Carnot
Para um motor reversível entre um reservatório quente a \(T_h\) e um frio a \(T_c\) (temperaturas absolutas):

\[
\eta_{\max} = 1 - \frac{T_c}{T_h}
\]

O limite **não depende do material** nem do engenho; depende só das temperaturas. É a tradução quantitativa da frase de 1824.

### Entropia
- **Clausius (1865):** grandeza de estado; num processo reversível, \(dS = \delta Q_{\rm rev}/T\). A palavra *Entropie* é cunhada neste artigo.
- **Boltzmann (1877):** \(S = k_B \ln \Omega\) (notação moderna); a entropia conta o número de microestados compatíveis com o macroestado. A segunda lei é estatística: o estado de maior entropia é o mais provável, não o único possível.
- **Lápide:** \(S = k \log W\); a notação com \(k\) foi consagrada por Planck.

### Arrow do tempo
A segunda lei dá uma direcção aos processos macroscópicos: o passado é mais ordenado do que o futuro, em média. Isto não resolve o problema filosófico da seta do tempo; dá-lhe uma âncora física.

### Morte térmica
Thomson (1852): a energia mecânica tende a dissipar-se em formas menos utilizáveis. Se o universo for um sistema isolado, caminha para um equilíbrio térmico — um estado de máxima entropia. É uma extrapolação cosmológica, não uma prova experimental.

---

## 2. As três propriedades que o teaser recapitula

1. **Nenhuma máquina real devolve tudo o que recebe.** Há sempre perda, atrito, calor que não se converte. A desordem aumenta.
2. **O limite não depende do material nem do engenho.** É universal: só as temperaturas contam. Um motor perfeito é uma abstracção; o limite é real.
3. **Foi descoberto olhando para máquinas, não para a natureza íntima do calor.** Carnot não sabia o que era o calor; sabia o que era um ciclo. A estrutura sobreviveu à teoria errada.

---

## 3. Informação e física (teaser)

### Landauer (1961)
Apagar um bit de informação, numa operação logicamente irreversível, dissipa pelo menos

\[
E_{\min} = k_B T \ln 2
\]

À temperatura ambiente (~300 K), \(E_{\min} \approx 2{,}9 \times 10^{-21}\) J por bit (≈ 2,9 zJ). É um limite teórico; os computadores reais dissipam muito mais. Não dizer que “apagar um bit custa exactamente kT ln 2”.

- **Referência:** R. Landauer, “Irreversibility and Heat Generation in the Computing Process”, *IBM Journal of Research and Development* 5 (1961), 183–191. DOI: 10.1147/rd.53.0183.

### Shannon (1948) e Jaynes (1957)
- Shannon define a entropia da informação: \(H = -\sum p_i \log p_i\). É uma medida de incerteza, não de desordem física.
- Jaynes (1957) mostra que a mecânica estatística pode ser derivada como inferência de máxima entropia, dado o que sabemos. A ponte entre entropia termodinâmica e informação é formal, mas profunda.
- **Referências:** C. E. Shannon, “A Mathematical Theory of Communication”, *Bell System Technical Journal* 27 (1948), 379–423; E. T. Jaynes, “Information Theory and Statistical Mechanics”, *Physical Review* 106 (1957), 620–630.

### Wheeler (1990): “it from bit”
Wheeler propõe que a física, no fundo, é informação: cada “it” deriva de respostas binárias a perguntas. É uma hipótese filosófico-física, não uma teoria estabelecida.
- **Referência:** J. A. Wheeler, “Information, Physics, Quantum: The Search for Links”, in W. H. Zurek (ed.), *Complexity, Entropy and the Physics of Information* (Addison-Wesley, 1990), pp. 3–28.

### Vopson (2022–2023): “segunda lei da infodinâmica”
- **O que é:** uma proposta de que a entropia da informação (em sistemas digitais, genéticos, etc.) diminui ou se mantém constante, enquanto a entropia termodinâmica aumenta. O autor usa-a para sugerir que vivemos numa simulação.
- **Estatuto:** publicada em *AIP Advances* com revisão por pares, mas **não é uma lei aceite pela comunidade**. Há críticas e reformulações publicadas (ex.: H. Crecraft, “The Second Law of Infodynamics: A Thermocontextual Reformulation”, *Entropy* 27 (2025), 22, DOI: 10.3390/e27010022).
- **No vídeo:** mencionar como **hipótese contestada**, com marcador de especulação. Nunca como facto.
- **Referências:** M. M. Vopson, “The second law of infodynamics and its implications for the simulated universe hypothesis”, *AIP Advances* 13 (2023), 105308, DOI: 10.1063/5.0173278; M. M. Vopson & S. Lepadatu, “Second law of information dynamics”, *AIP Advances* 12 (2022), 075310, DOI: 10.1063/5.0100358.

---

## 4. Perguntas do teaser (rascunho)

1. «Que perdas inevitáveis tem uma máquina que pensa?»
   - Âncora de rodapé: Landauer 1961 — apagar informação tem um custo energético mínimo.
2. «Há um limite que valha para qualquer mecanismo, neurónios ou silício?»
   - Sem resposta. A analogia com Carnot é uma pergunta, não uma tese.
3. «E se informação e física forem a mesma coisa vista de dois lados?»
   - Wheeler, Shannon/Jaynes, Landauer; Vopson como hipótese contestada.

**Frase final (especulação assumida):** «E se o universo, ao construir-se, também for o modo de ele se conhecer?»

---

## 5. Rigor e limites

- Não dizer que a entropia é “desordem” sem qualificar: é uma medida de dispersão de energia / número de microestados. “Desordem” é uma analogia útil, não uma definição.
- Não dizer que a segunda lei proíbe flutuações: em sistemas pequenos, há flutuações; a lei é estatística.
- Não dizer que a morte térmica é um facto observado: é uma extrapolação baseada em modelos cosmológicos.
- Não dizer que Landauer se aplica directamente ao cérebro: é um limite para operações lógicas irreversíveis, não uma medida do custo do pensamento.
