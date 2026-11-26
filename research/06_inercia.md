# 06 — Inércia 2026: regras e conflito com o TTS

**Evento:** Inércia 2026 — Festival de Arte Digital e Música, 4–6 dezembro 2026, Incrível Almadense, Almada.
**Tema oficial:** **TEMPO** (“Não há tempo como o presente… Este ano, vamos dar tempo ao tempo”).
**Site:** https://2026.inercia.pt/pt/ (consultado em 26 nov. 2026).

## Regras relevantes (citação curta)

Da página “Participar” (https://2026.inercia.pt/pt/participate/):

> «Todas as produções enviadas devem ser originais, com os seus próprios direitos de autor e não devem ter sido tornadas públicas anteriormente. A reutilização de elementos para criar um trabalho derivado de outra pessoa é aceite, mas dentro dos limites do razoável e devidamente creditado.»

> «Seguindo os desenvolvimentos da tecnologia recente dos modelos de inteligência artificial que permitem a geração de conteúdo artistico generativo, adaptamos as regras da Inércia este ano para não permitir a inclusão de obras desenvolvidas com recurso a este tipo de tecnologia em todas as diversas mostras e competições. Para quem gosta de explorar esta nova tecnologia temos uma nova categoria onde podem mostrar os vossos trabalhos usando ferramentas de AI generativa…»

> «Os direitos de autoria continuam a ser exclusivamente teus, por omissão distribuimos as obras sobre uma liçenca Creative Commons BY-NC-SA, se preferires outra por favor inclui essa informação no arquivo.»

## Categorias possíveis

- **Mostra Wild** — vídeos editados, animações, trailers/reels, instalações. A produção é mostrada **no máximo 5 minutos**. É a categoria natural para um vídeo-ensaio.
- **Mostra de genAI** — vídeos, música, imagens e demos feitos com genAI. Também **máximo 5 minutos** para vídeo.
- **Competição de Demos** — produções executáveis em tempo real; não é o nosso caso (o nosso é vídeo renderizado).

## O conflito

O plano usa **TTS neural** (Piper/VITS ou equivalente) para a narração. Um TTS neural é um modelo generativo: foi treinado com dados e gera áudio novo. À luz da regra de 2026, isso é “conteúdo artístico generativo” e **não é permitido na Mostra Wild**.

Há três saídas:

### A. Mostra de genAI (recomendada se o TTS for essencial)
- Inscrever o vídeo na Mostra de genAI, declarando: TTS neural para a narração; todo o resto é pesquisa, montagem, animação programática e som sintetizado por código.
- Vantagem: mantém a voz natural e o prazo.
- Desvantagem: a obra é apresentada como “genAI”, o que pode desviar a atenção do conteúdo; a Mostra de genAI não é a competição principal.

### B. Mostra Wild com voz não generativa
- Usar **espeak-ng** (síntese de formantes, baseada em regras, não num modelo generativo) ou gravar uma voz humana.
- Vantagem: cumpre a regra e mantém a categoria Wild.
- Desvantagem: espeak-ng soa robótico; uma voz humana exige gravação (o utilizador ou um voluntário).

### C. Duas versões
- Versão A (genAI) para a Mostra de genAI; versão B (voz humana/espeak) para a Mostra Wild e para a UC.
- Vantagem: cobre os dois públicos.
- Desvantagem: dobra o trabalho de mistura e legendagem; prazo curto.

## Outras notas de conformidade

- **Originalidade:** o vídeo é uma obra nova; os fac-símiles e retratos são PD; a fotografia de Jaquet-Droz é CC BY-SA 4.0. Se o vídeo for CC BY-SA 4.0, cumpre a atribuição e o share-alike. Se for CC BY-NC-SA, a fotografia CC BY-SA não pode ser incluída sem autorização — nesse caso, substituir por uma silhueta desenhada.
- **Não publicado anteriormente:** não publicar o vídeo antes da Inércia. Manter o repositório privado até à submissão.
- **Duração:** 5:00 no máximo; a Mostra Wild corta aos 5 minutos. O plano é 4:50–4:58 para margem.
- **Ficheiro de informação:** incluir `info.txt` com autor, título, categoria, ferramentas (incl. IA e para quê), bibliografia e licenças. A Inércia pede um ficheiro textual que contextualize a entrada.
- **Tema TEMPO:** o vídeo responde directamente ao tema (relógio, seta do tempo, morte térmica). Não é preciso forçar; já está no ADN.

## Decisão tomada no CHECKPOINT 1 — **B (Mostra Wild)**

O realizador escolheu a **Mostra Wild**, sem qualquer conteúdo generativo. A narração é gerada com **espeak-ng**, síntese de formantes por regras — não um modelo de aprendizagem profunda. As vozes neurais (Piper, edge-tts) ficam apenas como amostras de comparação em `script/voice_samples/`, **não são usadas** no vídeo.

`info.txt` deve declarar explicitamente: «Nenhum modelo generativo foi usado para áudio, imagem ou texto; a narração usa espeak-ng, síntese de formantes por regras.»

### Outras decisões do CHECKPOINT 1

- **Sem logótipos oficiais.** Usar marca tipográfica «FCUL · LEBB», preparada para substituição por SVG oficial (`build/assets/end_mark.svg`).
- **Aceites** o retrato de Clapeyron em baixa resolução (medalhão) e a Fig. 1 da edição inglesa de 1837 (declarada no ecrã e no `info.txt`).
- **Licença final: CC BY-SA 4.0**, indicada no `info.txt`, para cumprir a atribuição/share-alike da fotografia do Escritor de Jaquet-Droz.
- A opção **C** (duas versões) foi afastada por falta de margem; a opção **A** por conflito com a categoria escolhida.
