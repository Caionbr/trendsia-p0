# Validação em ambiente limpo

**Objetivo:** confirmar que a versão final pode ser instalada e executada seguindo **apenas o README**, sem nada do ambiente de desenvolvimento.

## Como foi feito

- **Pasta nova**, com uma cópia dos arquivos que fazem parte da entrega (os que o `.gitignore` não exclui): sem `.env`, sem `.venv`, sem `logs/` e sem caches. Foi uma cópia da pasta de trabalho, e não um `git clone` do GitHub, então o passo 2 do README (clonar) não foi executado.
- **Ambiente virtual novo**, criado do zero nessa pasta.
- Os demais comandos do README executados na ordem.
- Pré-requisitos do README já presentes no computador: Python 3.12, Git e Ollama com o modelo `qwen3.5:9b-q4_K_M`.

## Passos e resultados

| Passo do README | Comando | Resultado |
|---|---|---|
| Instalação 1: conferir o Ollama | `Invoke-RestMethod http://localhost:11434` | `Ollama is running` ✅ |
| Instalação 3: ambiente virtual | `python -m venv .venv` e `.venv\Scripts\Activate.ps1` | ambiente ativo, Python 3.12.0 ✅ |
| Instalação 4: dependências e programa | `pip install -r requirements.txt` e `pip install -e .` | requests 2.32.3, python-dotenv 1.0.1, pydantic 2.14.4, pytest 9.2.0 e triagem 0.1.0 instalados ✅ |
| Configuração | `Copy-Item .env.example .env` | `.env` criado; nenhum valor precisou ser alterado ✅ |
| Testes | `python -m pytest` | `58 passed` ✅ |
| Execução | `python -m triagem "chegou faltando o braço do boneco"` | `reclamacao` / `alta`, código de saída 0 ✅ |
| Execução com erro | `python -m triagem "   "` | `Erro: A mensagem está vazia...`, código de saída 1 ✅ |
| Logs | conteúdo de `logs/triagem.log` | arquivo criado automaticamente, com a execução e o erro, **sem o texto da mensagem** ✅ |

Trecho do log gerado (data omitida):

```
AAAA-MM-DD 18:44:13 INFO    triagem.principal: mensagem recebida (33 caracteres)
AAAA-MM-DD 18:44:42 INFO    triagem.cliente_llm: resposta do LLM: HTTP 200 em 29.3 s
AAAA-MM-DD 18:44:42 INFO    triagem.cliente_llm: tokens: 529 de entrada, 73 de saída
AAAA-MM-DD 18:44:42 INFO    triagem.principal: classificação: reclamacao / alta
AAAA-MM-DD 18:44:43 ERROR   triagem.principal: falha (EntradaInvalida): A mensagem está vazia. [...]
```

## Imagem Docker (outro ambiente limpo)

A imagem é montada do zero a partir do `Dockerfile` (Linux com Python 3.12, sem nada do computador de desenvolvimento):

| Teste | Comando | Resultado |
|---|---|---|
| Testes automáticos no container | `docker run --rm -e RODAR_TESTES=true <imagem>` | `58 passed` ✅ |
| Triagem no container, com o Ollama local | `docker run ... -e MENSAGEM="Oi! Quanto sai uma miniatura de 10 cm pintada?"` | `orcamento` / `alta`, com os logs no terminal e sem o texto da mensagem ✅ |

## Problemas encontrados

Nenhum problema de instalação ou execução apareceu seguindo o README.

## Limitação desta validação

A validação foi feita **no mesmo computador** do desenvolvimento, em pasta e ambiente virtual novos. Python, Git e Ollama já estavam instalados, e o PowerShell já permitia scripts locais, então esses passos não foram exercitados. Depois desta validação, o README ganhou o passo `Set-ExecutionPolicy` e a forma de ler o log com acentos no PowerShell, e o programa ganhou dois testes (60 no total).
