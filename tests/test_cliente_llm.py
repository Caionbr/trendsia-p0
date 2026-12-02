"""Testes do cliente do LLM com respostas e erros simulados (o requests.post é substituído por um mock)."""

import warnings
from dataclasses import replace
from unittest.mock import patch

import pytest
import requests
from urllib3.exceptions import InsecureRequestWarning

from triagem.cliente_llm import chamar_llm, montar_cabecalhos, montar_corpo
from triagem.erros import (
    CredencialInvalida,
    FalhaComunicacao,
    LLMIndisponivel,
    RespostaInesperada,
    TempoEsgotado,
)

from conftest import resposta_falsa, resposta_ollama

MENSAGENS = [{"role": "user", "content": "teste"}]
POST = "triagem.cliente_llm.requests.post"


# ---------- Preparação da solicitação ----------

def test_corpo_basico_sem_parametros_de_geracao(config):
    corpo = montar_corpo(config, MENSAGENS)
    assert corpo["model"] == "modelo-teste"
    assert corpo["messages"] == MENSAGENS
    assert corpo["stream"] is False
    assert corpo["think"] is False
    assert "options" not in corpo  # nada configurado: usa o padrão do Ollama
    assert "keep_alive" not in corpo


def test_corpo_inclui_so_os_parametros_configurados(config):
    config = replace(config, temperatura=0.0, max_tokens=300, keep_alive="10m")
    corpo = montar_corpo(config, MENSAGENS)
    assert corpo["options"] == {"temperature": 0.0, "num_predict": 300}  # seed não configurada
    assert corpo["keep_alive"] == "10m"


def test_cabecalho_de_autorizacao_so_com_chave(config):
    assert montar_cabecalhos(config) == {}
    assert montar_cabecalhos(replace(config, api_key="segredo")) == {"Authorization": "Bearer segredo"}


def test_requisicao_vai_para_api_chat_com_timeout_e_ssl(config):
    with patch(POST, return_value=resposta_ollama("{}")) as post:
        chamar_llm(config, MENSAGENS)
    argumentos = post.call_args
    assert argumentos.args[0] == "http://localhost:11434/api/chat"
    assert argumentos.kwargs["timeout"] == 30
    assert argumentos.kwargs["verify"] is True


# ---------- Respostas simuladas ----------

def test_resposta_de_sucesso_devolve_o_conteudo(config):
    with patch(POST, return_value=resposta_ollama('{"categoria": "outro"}')):
        assert chamar_llm(config, MENSAGENS) == '{"categoria": "outro"}'


@pytest.mark.parametrize(
    "status, erro_esperado",
    [
        (401, CredencialInvalida),
        (403, CredencialInvalida),
        (404, FalhaComunicacao),
        (500, LLMIndisponivel),
        (502, LLMIndisponivel),
        (400, FalhaComunicacao),
    ],
)
def test_status_http_de_erro(config, status, erro_esperado):
    with patch(POST, return_value=resposta_falsa(status)):
        with pytest.raises(erro_esperado, match=str(status)):
            chamar_llm(config, MENSAGENS)


@pytest.mark.parametrize(
    "resposta",
    [resposta_falsa(200, json_invalido=True), resposta_falsa(200, {"resultado": "ok"})],
    ids=["nao-e-json", "sem-campo-message"],
)
def test_resposta_que_nao_e_do_ollama(config, resposta):
    with patch(POST, return_value=resposta):
        with pytest.raises(RespostaInesperada):
            chamar_llm(config, MENSAGENS)


# ---------- Erros de comunicação simulados ----------

@pytest.mark.parametrize(
    "falha, erro_esperado",
    [
        (requests.exceptions.ConnectionError(), LLMIndisponivel),  # Ollama desligado
        (requests.exceptions.ReadTimeout(), TempoEsgotado),
        (requests.exceptions.SSLError(), FalhaComunicacao),  # certificado autoassinado
        (requests.exceptions.InvalidURL(), FalhaComunicacao),
    ],
    ids=["desligado", "timeout", "certificado", "url-invalida"],
)
def test_falhas_de_comunicacao(config, falha, erro_esperado):
    with patch(POST, side_effect=falha):
        with pytest.raises(erro_esperado):
            chamar_llm(config, MENSAGENS)


def test_certificado_orienta_a_usar_verify_ssl(config):
    with patch(POST, side_effect=requests.exceptions.SSLError()):
        with pytest.raises(FalhaComunicacao, match="LLM_VERIFY_SSL=false"):
            chamar_llm(config, MENSAGENS)


# ---------- Aviso da verificação de certificado ----------

def post_que_emite_o_aviso(*_args, **_kwargs):
    """Imita a urllib3, que avisa com o endereço do servidor quando a verificação está desligada."""
    warnings.warn("request made to host 'endereco-interno'", InsecureRequestWarning)
    return resposta_ollama("{}")


def test_sem_verificacao_o_aviso_com_o_endereco_e_trocado_por_um_registro(config, recwarn, caplog):
    caplog.set_level("INFO", logger="triagem")
    with patch(POST, side_effect=post_que_emite_o_aviso):
        chamar_llm(replace(config, verificar_ssl=False), MENSAGENS)
    assert len(recwarn) == 0  # o aviso da urllib3 foi silenciado
    assert "verificação do certificado HTTPS desligada" in caplog.text
    assert "endereco-interno" not in caplog.text


def test_com_verificacao_nada_e_silenciado(config, recwarn, caplog):
    caplog.set_level("INFO", logger="triagem")
    with patch(POST, side_effect=post_que_emite_o_aviso):
        chamar_llm(config, MENSAGENS)
    assert len(recwarn) == 1
    assert "desligada" not in caplog.text
