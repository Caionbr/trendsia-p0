# Relatório de execução: triagem de mensagens de clientes com LLM

Projeto P0 da formação TrendsIA. O programa classifica mensagens de clientes de uma pequena empresa de impressão 3D por **categoria** e **urgência**, com um resumo e uma ação sugerida, para indicar o que responder primeiro. O LLM é o Ollama rodando localmente com o modelo `qwen3.5:9b-q4_K_M`, chamado pela API REST `/api/chat`.

## 1. Evolução por nível

**Básico (`p0-basico`).** Fluxo completo em um único arquivo: leitura da configuração do `.env`, mensagem recebida pelo terminal, chamada ao Ollama com `requests` e exibição da categoria, da urgência, do resumo e da ação sugerida. Dependências com versões fixas, `.env.example`, `.gitignore` e README. Nos 12 exemplos, a categoria acertou em 11.

**Extra: plataforma Devel (`p0-basico-devel`).** O mesmo código passou a rodar no LLM institucional, empacotado em uma imagem Docker. Para isso foi criada a variável `LLM_VERIFY_SSL`, porque o servidor interno usa um certificado autoassinado.

**Intermediário (`p0-intermediario`).** O código foi separado em módulos: configuração, entrada, prompt, cliente do LLM, parser, saída e erros. As falhas passaram a gerar mensagens claras em português, sem o erro técnico do Python, e a encerrar com código de saída 1: entrada vazia, configuração ausente ou inválida, credencial recusada (HTTP 401/403), serviço indisponível (incluindo HTTP 5xx), modelo não encontrado, certificado, tempo esgotado e resposta fora do formato. A resposta passou a ser validada com pydantic, e o pedido ao Ollama passou a incluir o esquema JSON esperado. Também entraram a categoria `status_pedido`, a urgência alta para orçamentos e a chave de acesso opcional (`LLM_API_KEY`). A categoria acertou em 12 dos 12 exemplos e em 20 de 21 mensagens.

**Avançado (`p0-avancado`).** Os parâmetros de geração do LLM (temperatura, limite de tokens, semente e tempo em memória) passaram a ser configuráveis sem mudar o código. Entraram também logs da execução sem dados sensíveis e 60 testes automáticos com respostas simuladas, que também rodam dentro da imagem Docker. O README passou a documentar as versões. A instalação foi validada a partir do GitHub em outra distro do PC.

## 2. Decisões principais

| Decisão | Alternativa considerada | Justificativa |
|---|---|---|
| Usar o **Ollama local** como LLM principal | O LLM institucional da plataforma Devel ou uma API paga | Gratuito, sem chave para proteger, executável no terminal e reprodutível por qualquer pessoa. Usa a mesma API do LLM institucional, então trocar de um para o outro é só mudar `LLM_URL`. O custo é a lentidão sem GPU. |
| Chamar a API com **`requests`** | A biblioteca `ollama` | Deixa explícitos o endereço, o corpo da requisição, o tempo limite, a verificação do certificado, os cabeçalhos e o tratamento de cada código HTTP. |
| Validar a resposta com **esquema JSON no pedido e pydantic na volta** | Converter o texto com `json.loads` e confiar no modelo | O Ollama só gera respostas no formato pedido, e o pydantic recusa categorias inexistentes e campos vazios. Uma resposta fora do formato vira uma mensagem clara, em vez de um resultado errado na tela. |
| Tornar a **verificação do certificado configurável** (`LLM_VERIFY_SSL`, padrão `true`) | Desligar a verificação de forma fixa | O padrão continua seguro. A verificação só é desligada, por escolha explícita, na rede interna da plataforma, onde o certificado é autoassinado. |
| Registrar nos logs **só dados sobre a execução** | Registrar a mensagem e a resposta completas | Mensagens de clientes podem ter dados pessoais. Os logs guardam o tamanho da mensagem, o tempo, o código HTTP, os tokens e a classificação, e nunca o texto, a chave ou o endereço do LLM. |

## 3. Testes e resultados

Os testes marcados como **real** usaram o Ollama. Os marcados como **simulado** são testes automáticos (pytest) em que um objeto falso faz o papel do servidor.

| Teste | Entrada ou situação | Resultado esperado | Resultado obtido |
|---|---|---|---|
| Classificação (real) | `chegou faltando o braço do boneco` | `reclamacao` / `alta`, código de saída 0 | `reclamacao` / `alta`, código 0 |
| Classificação (real) | `Tem código de rastreio do meu pedido?` | `status_pedido` / `media` | `status_pedido` / `media` |
| Avaliação (real) | 21 mensagens fictícias com resposta esperada | maioria correta | categoria correta em 20 e urgência em 21 |
| Entrada vazia (real) | `"   "` | mensagem clara, código 1 | `Erro: A mensagem está vazia...`, código 1 |
| Configuração inválida (real) | `LLM_TEMPERATURE=quente` | recusa antes de chamar o LLM | `Erro: LLM_TEMPERATURE deve ser um número.` |
| Serviço indisponível (real) | `LLM_URL` apontando para uma porta sem servidor | mensagem de conexão, código 1 | `Erro: Não foi possível conectar ao LLM...` |
| Modelo inexistente (real) | `LLM_MODEL=modelo-que-nao-existe` | mensagem sobre o HTTP 404 | `Erro: O servidor não encontrou o modelo...` |
| Tempo esgotado (real) | `LLM_TIMEOUT=1` | mensagem de tempo esgotado | `Erro: O LLM não respondeu dentro do limite de 1 s...` |
| Limite de tokens (real) | `LLM_MAX_TOKENS=10` | resposta cortada recusada | 10 tokens de saída; `Erro: O LLM respondeu fora do formato esperado...` |
| Certificado autoassinado (real, plataforma) | `LLM_VERIFY_SSL=true` | orientação para usar `false` | mensagem em uma linha, sem traceback |
| LLM ainda ligando (real, plataforma) | chamada logo após iniciar o container | serviço indisponível | `Erro: O servidor do LLM está com problemas (HTTP 502)...` |
| Credencial recusada (simulado) | servidor responde HTTP 401 | `CredencialInvalida` | passou |
| Resposta fora do formato (simulado) | `"categoria": "elogio"` | `RespostaInesperada` | passou |
| Logs sem dados sensíveis (simulado) | mensagem com nome e CPF fictícios e chave configurada | nada disso no log | passou |
| Suíte automática (simulado) | `python -m pytest` | todos os testes passam | `60 passed` no Windows, em outra distro do PC e na imagem Docker |

Detalhes em `evidencias/`.

## 4. Falhas e limitações

**Certificado autoassinado na plataforma Devel.**
- *O que aconteceu:* a primeira execução no LLM institucional falhou com `CERTIFICATE_VERIFY_FAILED: self-signed certificate`.
- *Como foi identificado:* pelos logs do container no portal.
- *Como foi tratado:* criação da variável `LLM_VERIFY_SSL`, `true` por padrão e `false` só na plataforma.
- *Por que permanece:* o certificado é do servidor da plataforma. Lá, a conexão é criptografada, mas a identidade do servidor não é verificada.

**Endereço interno exposto nos logs.**
- *O que aconteceu:* com a verificação desligada, um aviso da biblioteca urllib3 mostrava o nome do servidor interno nos logs da plataforma, embora a documentação dissesse que a URL não ia para os logs.
- *Como foi identificado:* lendo os logs dos testes na plataforma.
- *Como foi tratado:* o aviso foi silenciado e substituído por um registro próprio, sem o endereço, com dois testes automáticos novos. A correção foi confirmada na plataforma.

**Erros de classificação.**
- *O que aconteceu:* com a temperatura 0, a mensagem "N gosteui do produto" passou a ser classificada como `outro` / `baixa`. Além disso, "Eh bom" continua sendo tomada por cumprimento.
- *Como foi identificado:* repetindo a avaliação das 21 mensagens depois de cada mudança.
- *Como foi tratado:* foi acrescentado ao prompt um exemplo de insatisfação com o produto, e a primeira mensagem voltou a ser `reclamacao` / `alta`.
- *Por que permanece:* o exemplo veio de uma das mensagens avaliadas, então esse acerto não mede mensagens novas. O caso "Eh bom" é uma limitação do modelo; o impacto é pequeno, porque as duas categorias têm urgência baixa. A avaliação tem só 21 mensagens fictícias.

**Lentidão sem GPU.**
- *O que aconteceu:* no computador de desenvolvimento, cada resposta leva cerca de 30 segundos, e a primeira chamada, que carrega o modelo na memória, passou do limite inicial de 120 segundos.
- *Como foi tratado:* o limite padrão subiu para 300 segundos, e o `LLM_KEEP_ALIVE=10m` mantém o modelo carregado entre as chamadas.
- *Por que permanece:* depende do hardware. Na plataforma, com o LLM já carregado, a resposta levou cerca de 2 segundos.

## 5. Uso de IA no desenvolvimento

**Ferramenta:** Claude Code (extensão do VS Code), com o modelo Claude Opus 5.5 (Anthropic). O Ollama com o modelo Qwen não é ferramenta de apoio: é o LLM que o próprio programa chama.

O autor definiu o problema, as categorias, os critérios de urgência, as regras de negócio e as decisões de arquitetura. O assistente deu sugestões de tecnologias, de organização do código e de formas de trabalhar, e apoiou a escrita do código e da documentação. O autor escolheu o que adotar, ajustou o resultado e validou cada etapa com testes. A declaração completa está em `docs/uso-de-ia.md`.

| Etapa | Tarefa delegada | Resultado aproveitado | Correções ou alterações realizadas | Forma de verificação |
|---|---|---|---|---|
| Básico | Sugestões de estrutura do repositório e apoio na escrita do fluxo (configuração, prompt e chamada à API) | Estrutura, `requirements.txt`, `.env.example`, `.gitignore` e o primeiro programa | Categorias, critérios de urgência e a regra de nunca prometer reembolso, definidos pelo autor | Execução com as 12 mensagens de exemplo e com casos difíceis escritos pelo autor |
| Plataforma Devel | Sugestões para empacotar a aplicação com Docker e apoio na escrita do `Dockerfile` | Imagem Docker e a variável `LLM_VERIFY_SSL` | Decisão de levar o projeto à plataforma e escolha de manter a verificação do certificado ligada por padrão, pelo autor | Execução no portal e leitura dos logs |
| Intermediário | Sugestões de organização em módulos, de tratamento de erros e de validação com pydantic, e apoio na escrita do código | Os oito módulos e as mensagens de erro | Categoria `status_pedido`, orçamento com urgência alta, regras para insatisfação e elogios e chave de acesso opcional, definidos pelo autor | Erros provocados de propósito, no computador e na plataforma, e nova avaliação das mensagens |
| Avançado | Sugestões de parâmetros de geração, de registros e de testes com respostas simuladas, e apoio na escrita do código | Parâmetros configuráveis, `registro.py` e 60 testes | Exigência de que os mesmos testes rodem na plataforma; troca do aviso que expunha o endereço; ajuste do prompt após a queda na avaliação | Testes no Windows, em outra distro do PC, na imagem Docker e na plataforma |
| Documentação | Apoio na redação do README, das evidências e do relatório a partir dos resultados dos testes | Os documentos do repositório | Remoção de trechos, padronização do texto e revisão das conclusões pelo autor | Conferência dos números com os registros de `evidencias/` |

## 6. Reflexão final

**Principal aprendizado:** uma integração com LLM só se torna confiável com uma estrutura em volta do modelo: configuração fora do código, validação da resposta, tratamento de cada falha e registros que permitem entender a execução. Seguindo os princípios da formação (problema antes de ferramenta, evidência antes de opinião e simplicidade antes de complexidade), cada mudança foi medida antes de ser mantida. A validação em ambientes diferentes, como a plataforma Devel, a imagem Docker e outra distro, confirmou que a solução funciona fora do ambiente em que foi desenvolvida e trouxe ajustes que tornaram a entrega mais robusta.

**Competência mais desenvolvida:** a integração com uma API REST tratando as falhas (C03). Lidar com cada código HTTP, com o tempo limite e com o certificado, e transformar cada falha em uma mensagem útil, foi o que mais evoluiu do Básico para o Avançado.

**Aspecto a aprimorar:** a avaliação da qualidade da classificação. As 21 mensagens fictícias são um conjunto pequeno. O próximo passo é avaliar com mais mensagens, de preferência reais e anonimizadas, e fazer a comparação com uma classificação por palavras-chave, para medir o ganho de usar o LLM.
