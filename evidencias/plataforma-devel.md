# Execução na plataforma Devel (LLM institucional)

- **Código:** o mesmo do nível Básico, acrescido da variável `LLM_VERIFY_SSL`
- **Imagem Docker:** `python:3.12-slim` com o pacote `triagem` instalado, com 198 MB (o limite da plataforma é 1024 MB)
- **LLM:** o servidor Ollama interno da plataforma, com o modelo `qwen3.5:9b-q4_K_M`, o mesmo usado localmente

## Configuração no portal

| Campo | Valor |
|---|---|
| Porta do container | `8080` (exigida pelo portal; o programa não escuta nenhuma porta) |
| `LLM_URL` | o endereço do LLM interno informado no guia da plataforma |
| `LLM_MODEL` | `qwen3.5:9b-q4_K_M` |
| `LLM_TIMEOUT` | `300` |
| `ESPERA_LLM` | `120` |
| `LLM_VERIFY_SSL` | `false` |
| `MENSAGEM` | `chegou faltando o braço do boneco` |

## Constatações

1. **O LLM interno só é alcançável de dentro da plataforma.** O programa precisa rodar num container lá, e não no computador local.
2. **O servidor usa um certificado HTTPS autoassinado.** Com a verificação padrão do `requests`, a chamada é recusada com `SSLError: CERTIFICATE_VERIFY_FAILED: self-signed certificate`. Por isso foi criada a variável `LLM_VERIFY_SSL`, que vale `true` por padrão e é definida como `false` apenas na plataforma.
3. **Sem terminal interativo:** a mensagem vem da variável `MENSAGEM`, e a saída aparece em **Logs**.
4. **O LLM liga junto com o container:** o portal indica "indisponível" até um container ser iniciado. O `ESPERA_LLM=120` faz o programa esperar antes de chamar o LLM.

## Resultado (Logs)

```
InsecureRequestWarning: Unverified HTTPS request is being made to host '<LLM interno>'. Adding certificate verification is strongly advised.
Categoria:     reclamacao
Urgência:      alta
Resumo:        Cliente relata falta de parte (braço) na peça recebida.
Ação sugerida: Aguardar envio do número do pedido para localizar a ocorrência e solicitar ao cliente fotos da embalagem e da peça para análise.
```

- **Classificação:** correta, e igual à da execução local.
- **Tempo de resposta:** cerca de 102 s entre o envio da requisição e a resposta. Foi a primeira chamada depois de iniciar, então o tempo inclui o carregamento do modelo.
- O aviso `InsecureRequestWarning` é esperado com `LLM_VERIFY_SSL=false` e foi mantido de propósito, para deixar visível que a verificação está desligada.

## Nível Intermediário na plataforma

A mesma imagem, montada com o código do nível Intermediário e com a mesma configuração do portal. A mensagem usada foi `Tem código de rastreio do meu pedido?`.

| Teste | Configuração alterada | Resultado nos Logs |
|---|---|---|
| Funcionamento | nenhuma | `status_pedido` / `media`, resposta cerca de 100 s depois do fim da espera (o LLM ainda estava terminando de ligar) |
| Certificado | `LLM_VERIFY_SSL=true` | `Erro: Não foi possível verificar o certificado HTTPS do servidor do LLM. Se for um servidor interno com certificado autoassinado, defina LLM_VERIFY_SSL=false.` |
| Sem espera, LLM já ligado | `ESPERA_LLM=0`, com o LLM disponível | `status_pedido` / `media` em **cerca de 2 s** |
| Sem espera, LLM desligado | `ESPERA_LLM=0`, com o LLM indisponível | `Erro: O servidor do LLM está com problemas (HTTP 502). Tente novamente em alguns minutos.` |
| Mensagem vazia | `MENSAGEM=` | `Erro: A mensagem está vazia. Informe o texto do cliente: [...] na plataforma Devel, na variável MENSAGEM.` |

### Constatações

- **Com o LLM ligado, a plataforma responde em cerca de 2 s**, contra 30 a 75 s no computador local sem GPU. As outras execuções levaram cerca de 100 s, provavelmente por causa do carregamento do modelo na primeira chamada.
- **Enquanto o LLM liga, a plataforma devolve HTTP 502** (Bad Gateway), e não uma falha de conexão. O programa trata esse caso como serviço indisponível. É isso que justifica o `ESPERA_LLM`.
- Todos os erros aparecem nos Logs como **uma única linha**, sem traceback.

## Nível Avançado na plataforma

Imagem de 232 MB com o código e os testes do nível Avançado. Além da configuração anterior, o portal recebeu `LLM_TEMPERATURE=0`, `LLM_MAX_TOKENS=300` e `LLM_KEEP_ALIVE=10m`. A mensagem usada foi `N gosteui do produto`.

| Teste | Configuração alterada | Resultado nos Logs |
|---|---|---|
| Testes automáticos | `RODAR_TESTES=true` | `58 passed` em 0,15 s (Linux, Python 3.12.16) |
| Isolamento dos testes | `RODAR_TESTES=true` com `LLM_TEMPERATURE=quente` e, depois, com `LLM_MAX_TOKENS=10` | `58 passed` nos dois casos: os testes ignoram as variáveis do ambiente |
| Triagem com logs | `RODAR_TESTES=false` | `reclamacao` / `alta`; HTTP 200 em 103,0 s; 524 tokens de entrada e 66 de saída |
| Parâmetro inválido | `LLM_TEMPERATURE=quente` | `falha (ConfiguracaoInvalida): LLM_TEMPERATURE deve ser um número.`, sem enviar requisição ao LLM |
| Limite de tokens baixo | `LLM_MAX_TOKENS=10` | HTTP 200 em 100,4 s; 10 tokens de saída; `falha (RespostaInesperada): O LLM respondeu fora do formato esperado (a resposta não é um JSON válido). Tente novamente.` |

### Constatações

- **Mesmo resultado nos dois ambientes:** para esta mensagem, o computador local e a plataforma devolveram a mesma classificação, o mesmo resumo, a mesma ação e a mesma contagem de tokens.
- **O tempo quase não depende do tamanho da resposta:** 103,0 s para 66 tokens e 100,4 s para 10. Isso indica que a espera é dominada por algo anterior à geração, provavelmente o carregamento do modelo.
- **Privacidade:** os registros do programa não contêm a mensagem, a chave nem a URL. Já o aviso `InsecureRequestWarning`, emitido pela biblioteca urllib3, mostrava o nome do servidor nos Logs. **Correção feita depois destes testes:** o programa silencia esse aviso e registra `verificação do certificado HTTPS desligada`, sem o endereço. A correção foi conferida com um servidor HTTPS local de certificado autoassinado e por dois testes automáticos novos (60 no total). **Novo teste na plataforma:** com a imagem corrigida, os Logs mostraram só o registro próprio, sem o nome do servidor, e a mesma classificação (`reclamacao` / `alta`, HTTP 200 em 102,3 s, 66 tokens de saída).
