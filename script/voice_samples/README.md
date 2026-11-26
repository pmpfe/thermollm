# Amostras de voz — CHECKPOINT 1

Quatro amostras da **mesma frase** (`sample.txt`, 26 palavras), geradas em 26 nov. 2026 para comparar timbre e ritmo. Não são a narração final.

> «Em 1824, um jovem engenheiro francês fez uma pergunta simples: quanto pode render uma máquina? A resposta não dependia do material, nem do engenho.»

| Ficheiro | Motor | Voz | Parâmetros | Duração | Palavras/min |
|---|---|---|---|---|---|
| `sample_piper.wav` | Piper 1.8.0 (VITS, **neural**, local) | `pt_PT-tugao-medium` (masculino) | `length_scale=1.0`, 22 050 Hz | 8,5 s | ≈ 184 |
| `edge_raquel.mp3` | edge-tts 7.3.1 (Azure **neural**, online) | `pt-PT-RaquelNeural` (feminino) | rate padrão | 13,0 s | ≈ 120 |
| `edge_duarte.mp3` | edge-tts 7.3.1 (Azure **neural**, online) | `pt-PT-DuarteNeural` (masculino) | rate padrão | 11,5 s | ≈ 135 |
| `sample_espeak.wav` | espeak-ng (formantes, **não generativo**) | `pt` | velocidade padrão, 22 050 Hz | 14,7 s | ≈ 106 |
| `sample_neural_raquel.mp3` | edge-tts 7.3.1 (Azure **neural**, online) | `pt-PT-RaquelNeural` | `rate=-22%` (v0.5) | 14,7 s | ≈ 106 |

## Notas

- O ritmo pedido no enunciado é **lento**. A amostra Piper saiu rápida (≈184 ppm); na narração final terá de se aumentar `length_scale` para ≈1,35–1,5, ou inserir pausas explícitas. As amostras edge também devem ser abrandadas (`rate=-15%` a `-25%`).
- O espeak-ng é a única opção que, em princípio, não entra na regra de genAI da Inércia — mas soa sintético. A alternativa conforme é **voz humana gravada**.
- **Licenças/termos [NÃO CONFIRMADO]:** o ficheiro de modelo Piper não inclui metadados de licença; o uso do edge-tts depende dos termos do serviço Microsoft. Antes de submeter, confirmar termos de uso e atribuição exigida para cada voz. Não assumir que são domínio público.
## Decisão (CHECKPOINT 1)

Escolhida a opção **B — Mostra Wild, sem genAI**. A voz final é **espeak-ng** (`-v pt -s 130`), a única amostra que não depende de um modelo generativo. `script/make_voice.py` aplica um dicionário de respelling apenas à entrada do espeak-ng (nomes próprios); o texto visível permanece o de `script/GUIAO.md`. As três vozes neurais serviram apenas de comparação e **não entram no vídeo**. A narração completa, gerada frase a frase a partir de `script/GUIAO.md`, está em `build/audio/lines/` e `build/audio/narration_preview.wav` (4:54).

Para substituir por voz humana: gravar um ficheiro por ID (`L01.wav` … `L40.wav`) com os mesmos tempos de `build/audio/timing.json`; a imagem não muda.

## Actualização v0.5

A pedido do realizador, `edge-tts` voltou a ser usado: a variante principal do filme tem `pt-PT-RaquelNeural` com taxa adaptada por frase (`build/voice_neural.py`), enquanto `build/audio.py` continua a gerar a variante espeak-ng, rule-based. **Os termos de uso do edge-tts e a compatibilidade com a regra «sem genAI» da Mostra Wild não foram confirmados** — ver `QA.md`. As três amostras acima continuam a documentar a comparação feita no CHECKPOINT 1.
