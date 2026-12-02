"""Testes do prompt e do tratamento de respostas simuladas do LLM (parser)."""

import typing

import pytest

from triagem.erros import RespostaInesperada
from triagem.parser import Classificacao, interpretar_resposta
from triagem.prompt import PROMPT_SISTEMA, montar_mensagens

from conftest import CLASSIFICACAO_VALIDA


def test_mensagens_tem_instrucoes_e_mensagem_do_cliente():
    mensagens = montar_mensagens("Boa noite!")
    assert mensagens[0] == {"role": "system", "content": PROMPT_SISTEMA}
    assert mensagens[1] == {"role": "user", "content": "Boa noite!"}


def test_todas_as_categorias_e_urgencias_aceitas_estao_no_prompt():
    """O prompt e o parser precisam concordar: o LLM tem de conhecer todas as opções válidas."""
    for campo in ("categoria", "urgencia"):
        for valor in typing.get_args(Classificacao.model_fields[campo].annotation):
            assert valor in PROMPT_SISTEMA


def test_resposta_valida_e_convertida():
    classificacao = interpretar_resposta(CLASSIFICACAO_VALIDA)
    assert classificacao.categoria == "reclamacao"
    assert classificacao.urgencia == "alta"


@pytest.mark.parametrize(
    "resposta, problema",
    [
        ("A mensagem parece uma reclamação.", "não é um JSON válido"),
        ('{"categoria": "elogio", "urgencia": "baixa", "resumo": "x", "acao_sugerida": "y"}', "categoria"),
        ('{"categoria": "outro", "urgencia": "urgente", "resumo": "x", "acao_sugerida": "y"}', "urgencia"),
        ('{"categoria": "outro", "urgencia": "baixa", "resumo": "", "acao_sugerida": "y"}', "resumo"),
        ('{"categoria": "outro", "urgencia": "baixa", "resumo": "x"}', "acao_sugerida"),
    ],
    ids=["texto-livre", "categoria-inexistente", "urgencia-inexistente", "resumo-vazio", "sem-acao"],
)
def test_resposta_fora_do_formato_e_recusada(resposta, problema):
    with pytest.raises(RespostaInesperada, match=problema):
        interpretar_resposta(resposta)


def test_erro_de_formato_nao_repete_o_conteudo_da_resposta():
    """A mensagem de erro não pode copiar o texto gerado (pode conter dados do cliente)."""
    with pytest.raises(RespostaInesperada) as erro:
        interpretar_resposta('{"categoria": "elogio", "urgencia": "baixa", "resumo": "CPF 123", "acao_sugerida": "y"}')
    assert "CPF" not in str(erro.value)
