"""Testes da validação da entrada (a mensagem do cliente)."""

import pytest

from triagem.entrada import obter_mensagem, validar_mensagem
from triagem.erros import EntradaInvalida


def test_mensagem_normal_e_aceita():
    assert validar_mensagem("Quanto custa o frete?") == "Quanto custa o frete?"


def test_espacos_nas_pontas_sao_removidos():
    assert validar_mensagem("   Boa noite!  ") == "Boa noite!"


@pytest.mark.parametrize("vazia", ["", "   ", "\n\t "], ids=["vazia", "espacos", "quebras-de-linha"])
def test_mensagem_vazia_e_recusada(vazia):
    with pytest.raises(EntradaInvalida):
        validar_mensagem(vazia)


def test_argumentos_do_terminal_sao_juntados():
    assert obter_mensagem(["chegou", "quebrado"]) == "chegou quebrado"


def test_sem_argumentos_pede_a_mensagem(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _texto: "Oi, tudo bem?")
    assert obter_mensagem([]) == "Oi, tudo bem?"


def test_sem_terminal_para_digitar_e_tratado_como_vazio(monkeypatch):
    def sem_terminal(_texto):
        raise EOFError

    monkeypatch.setattr("builtins.input", sem_terminal)
    with pytest.raises(EntradaInvalida):
        obter_mensagem([])
