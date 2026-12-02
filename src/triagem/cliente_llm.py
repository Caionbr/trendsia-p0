"""Comunicação com o LLM (servidor Ollama) pela API REST /api/chat.

Este é o único módulo que faz chamadas de rede. Cada falha técnica do requests
é traduzida para um erro do programa, com uma mensagem clara.
"""

import logging
import time

import requests
import urllib3

from triagem.config import Config
from triagem.erros import (
    CredencialInvalida,
    FalhaComunicacao,
    LLMIndisponivel,
    RespostaInesperada,
    TempoEsgotado,
)

log = logging.getLogger(__name__)


def montar_corpo(config: Config, mensagens: list[dict], formato: dict | str = "json") -> dict:
    """Monta o corpo (JSON) da requisição. Só inclui os parâmetros de geração que foram configurados."""
    corpo = {
        "model": config.modelo,
        "messages": mensagens,
        "stream": False,
        "format": formato,  # pede a saída em JSON (ou no formato do esquema informado)
        "think": False,  # desliga o "raciocínio" visível do modelo
    }
    opcoes = {
        "temperature": config.temperatura,
        "num_predict": config.max_tokens,  # limite de tokens da resposta
        "seed": config.seed,
    }
    opcoes = {nome: valor for nome, valor in opcoes.items() if valor is not None}
    if opcoes:
        corpo["options"] = opcoes
    if config.keep_alive is not None:
        corpo["keep_alive"] = config.keep_alive
    return corpo


def montar_cabecalhos(config: Config) -> dict:
    """Cabeçalhos HTTP. A chave só é enviada se estiver configurada."""
    if config.api_key:
        return {"Authorization": f"Bearer {config.api_key}"}
    return {}


def chamar_llm(config: Config, mensagens: list[dict], formato: dict | str = "json") -> str:
    """Envia as mensagens ao LLM e devolve o texto da resposta (o conteúdo gerado pelo modelo)."""
    corpo = montar_corpo(config, mensagens, formato)
    log.info("enviando requisição ao LLM (modelo=%s)", config.modelo)
    if not config.verificar_ssl:
        # O aviso padrão da urllib3 mostra o endereço do servidor. Ele é trocado por um registro nosso, sem o endereço
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        log.warning("verificação do certificado HTTPS desligada (LLM_VERIFY_SSL=false)")
    inicio = time.perf_counter()
    try:
        resposta = requests.post(
            f"{config.url}/api/chat",
            json=corpo,
            headers=montar_cabecalhos(config),
            timeout=config.timeout,
            verify=config.verificar_ssl,
        )
    # A ordem importa: SSLError é um tipo de ConnectionError, então precisa vir antes
    except requests.exceptions.SSLError as erro:
        raise FalhaComunicacao(
            "Não foi possível verificar o certificado HTTPS do servidor do LLM. Se for um servidor "
            "interno com certificado autoassinado, defina LLM_VERIFY_SSL=false."
        ) from erro
    except requests.exceptions.ConnectionError as erro:
        raise LLMIndisponivel(
            "Não foi possível conectar ao LLM. Verifique se o Ollama está em execução "
            "e se LLM_URL está correto."
        ) from erro
    except requests.exceptions.Timeout as erro:
        raise TempoEsgotado(
            f"O LLM não respondeu dentro do limite de {config.timeout:g} s. "
            "Tente de novo ou aumente LLM_TIMEOUT."
        ) from erro
    except requests.exceptions.RequestException as erro:
        raise FalhaComunicacao("Falha na comunicação com o LLM. Verifique o valor de LLM_URL.") from erro

    duracao = time.perf_counter() - inicio
    log.info("resposta do LLM: HTTP %d em %.1f s", resposta.status_code, duracao)
    verificar_status(resposta.status_code)

    try:
        dados = resposta.json()
        conteudo = dados["message"]["content"]
    except (ValueError, KeyError, TypeError) as erro:
        raise RespostaInesperada(
            "O servidor respondeu num formato inesperado (não parece uma resposta do Ollama)."
        ) from erro

    # Contagem de tokens informada pelo Ollama (ajuda a entender custo e lentidão; não tem dado do cliente)
    log.info(
        "tokens: %s de entrada, %s de saída",
        dados.get("prompt_eval_count", "?"),
        dados.get("eval_count", "?"),
    )
    return conteudo


def verificar_status(codigo: int) -> None:
    """Traduz o código de status HTTP em um erro do programa, quando não for 200 (sucesso)."""
    if codigo == 200:
        return
    if codigo in (401, 403):
        raise CredencialInvalida(
            f"O servidor do LLM recusou o acesso (HTTP {codigo}). Verifique a chave em LLM_API_KEY."
        )
    if codigo == 404:
        raise FalhaComunicacao(
            "O servidor não encontrou o modelo ou o endereço (HTTP 404). "
            "Confira LLM_MODEL (o modelo precisa aparecer em 'ollama list') e LLM_URL."
        )
    if codigo >= 500:
        raise LLMIndisponivel(
            f"O servidor do LLM está com problemas (HTTP {codigo}). Tente novamente em alguns minutos."
        )
    raise FalhaComunicacao(f"O servidor do LLM respondeu com um erro inesperado (HTTP {codigo}).")
