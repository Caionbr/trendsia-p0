# Avaliação do nível Avançado: parâmetros de geração

- **Modelo:** `qwen3.5:9b-q4_K_M` no Ollama local, rodando na CPU
- **Mudança em relação ao Intermediário:** os parâmetros de geração passaram a ser enviados ao Ollama, configurados no `.env`: `LLM_TEMPERATURE=0`, `LLM_MAX_TOKENS=300` e `LLM_KEEP_ALIVE=10m`
- **Mensagens:** as mesmas 21 do Intermediário (12 exemplos, 6 casos difíceis e 3 casos novos)

## Primeira rodada: só os parâmetros novos

| | Intermediário | Avançado (1ª rodada) |
|---|---|---|
| Categoria correta | 20 de 21 | 19 de 21 |
| Urgência correta | 21 de 21 | 20 de 21 |
| Tempo médio por mensagem | 44 s | 36 s |
| Ações que mencionam reembolso | 0 | 0 |

Com temperatura 0, o modelo passa a escolher sempre a resposta mais provável. Para "N gosteui do produto", com erro de digitação, essa resposta passou a ser `outro` / `baixa`, quando o esperado é `reclamacao` / `alta` (insatisfação clara com o produto).

**Ajuste:** a descrição de `reclamacao` no prompt ganhou um exemplo: *"insatisfação clara com o produto (por exemplo, 'não gostei do produto', mesmo com erros de digitação)"*.

## Segunda rodada: com o ajuste no prompt (versão final)

| Grupo | Casos | Categoria correta | Urgência correta |
|---|---|---|---|
| Conjunto de 12 exemplos | 12 | **12** | **12** |
| Casos difíceis | 6 | **5** | **6** |
| Casos novos | 3 | **3** | **3** |
| **Total** | **21** | **20 (95%)** | **21 (100%)** |

- **Tempo médio:** 31,6 s por mensagem (mínimo 26 s, máximo 38 s). Os tempos das rodadas (44 s, 36 s e 32 s) **não são comparáveis entre si**: as duas primeiras rodaram ao mesmo tempo que outras tarefas no computador. Por isso, a diferença não pode ser atribuída aos parâmetros de geração.
- **Tamanho das respostas:** de 62 a 74 tokens de saída nas execuções avulsas em que o log foi consultado, bem abaixo do limite de 300 (`LLM_MAX_TOKENS`). O total de tokens não foi registrado nas 21 mensagens da avaliação.
- **Reembolso:** nenhuma das 21 ações sugeridas menciona reembolso, troca ou compensação.
- **Texto:** nesta rodada, os resumos e as ações saíram sem os erros de português vistos antes (como "orçemento").
- **Único erro restante:** "Eh bom" continua classificado como `saudacao` (esperado: `outro`). As duas categorias têm urgência baixa, então a prioridade de atendimento não muda.

- **Cuidado na leitura:** o exemplo acrescentado ao prompt veio de uma das próprias mensagens avaliadas ("N gosteui do produto"). O acerto nessa mensagem, portanto, não mede como o modelo se sairia com mensagens novas.

## Exemplos de saída da versão final

| Mensagem | Classificação | Ação sugerida |
|---|---|---|
| chegou faltando o braço do boneco | reclamacao / alta | Peça ao cliente fotos do produto e o número do pedido para analisar o caso. |
| N gosteui do produto | reclamacao / alta | Peça fotos do produto e o número do pedido para analisar o caso. |
| Tem código de rastreio do meu pedido? | status_pedido / media | Verifique o status do pedido e envie o número de rastreamento ao cliente. |
| Ja vi melhor, pelo preco eh ok | outro / baixa | Agradeça o comentário e pergunte se há interesse em fazer um pedido ou solicitar mais informações. |
