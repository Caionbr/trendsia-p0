"""Preparações compartilhadas pelos testes (o pytest carrega este arquivo automaticamente).

Nenhum teste chama o LLM de verdade: as respostas do servidor são simuladas (mock).
"""

import logging
import os
from unittest.mock import Mock

import pytest

from triagem.config import Config


@pytest.fixture(autouse=True)
def ambiente_isolado(monkeypatch):
    """Roda antes de cada teste: apaga as variáveis do programa e ignora o arquivo .env.

    Assim o resultado não depende da máquina nem da configuração de quem roda os testes.
    """
    for nome in list(os.environ):
        if nome.startswith(("LLM_", "LOG_")):
            monkeypatch.delenv(nome)
    monkeypatch.setattr("triagem.config.load_dotenv", lambda: None)
    monkeypatch.setattr("triagem.registro.load_dotenv", lambda: None)
    yield
    # Depois do teste: remove destinos de log que o teste tenha criado
    pacote = logging.getLogger("triagem")
    for destino in list(pacote.handlers):
        if not isinstance(destino, logging.NullHandler):
            pacote.removeHandler(destino)
            destino.close()


@pytest.fixture
def config():
    """Uma configuração válida, igual à de uso local."""
    return Config(
        url="http://localhost:11434",
        modelo="modelo-teste",
        timeout=30,
        verificar_ssl=True,
        api_key=None,
    )


def resposta_falsa(status=200, dados=None, json_invalido=False):
    """Cria um objeto que imita a resposta do requests.post."""
    resposta = Mock()
    resposta.status_code = status
    if json_invalido:
        resposta.json.side_effect = ValueError("não é JSON")
    else:
        resposta.json.return_value = dados if dados is not None else {}
    return resposta


def resposta_ollama(conteudo: str):
    """Resposta falsa no formato do Ollama, com o texto gerado pelo "modelo"."""
    return resposta_falsa(
        200,
        {"message": {"role": "assistant", "content": conteudo}, "prompt_eval_count": 10, "eval_count": 5},
    )


CLASSIFICACAO_VALIDA = (
    '{"categoria": "reclamacao", "urgencia": "alta", '
    '"resumo": "Peça chegou quebrada.", "acao_sugerida": "Pedir fotos e o número do pedido."}'
)
