"""Testes do fluxo completo (python -m triagem) com o LLM simulado, incluindo o conteúdo dos logs."""

from unittest.mock import patch

import pytest
import requests

from triagem.__main__ import main

from conftest import CLASSIFICACAO_VALIDA, resposta_ollama

POST = "triagem.cliente_llm.requests.post"
MENSAGEM_SENSIVEL = "Sou Maria, CPF 123.456.789-00, meu boneco chegou quebrado"
CHAVE = "chave-super-secreta"


@pytest.fixture
def ambiente(monkeypatch, tmp_path):
    """Configuração completa, com chave e log em arquivo numa pasta temporária."""
    monkeypatch.setenv("LLM_URL", "https://endereco-interno.exemplo:9001")
    monkeypatch.setenv("LLM_MODEL", "modelo-teste")
    monkeypatch.setenv("LLM_API_KEY", CHAVE)
    arquivo = tmp_path / "logs" / "triagem.log"
    monkeypatch.setenv("LOG_ARQUIVO", str(arquivo))
    return arquivo


def rodar(monkeypatch, *argumentos):
    monkeypatch.setattr("sys.argv", ["triagem", *argumentos])
    main()


def test_fluxo_completo_mostra_a_classificacao(ambiente, monkeypatch, capsys):
    with patch(POST, return_value=resposta_ollama(CLASSIFICACAO_VALIDA)) as post:
        rodar(monkeypatch, MENSAGEM_SENSIVEL)
    saida = capsys.readouterr().out
    assert "Categoria:     reclamacao" in saida
    assert "Urgência:      alta" in saida
    # A chave configurada foi enviada no cabeçalho
    assert post.call_args.kwargs["headers"] == {"Authorization": f"Bearer {CHAVE}"}


def test_log_registra_a_execucao_sem_dados_sensiveis(ambiente, monkeypatch):
    with patch(POST, return_value=resposta_ollama(CLASSIFICACAO_VALIDA)):
        rodar(monkeypatch, MENSAGEM_SENSIVEL)
    log = ambiente.read_text(encoding="utf-8")
    # O que ajuda a entender a execução está no log...
    assert "configuração carregada" in log
    assert f"mensagem recebida ({len(MENSAGEM_SENSIVEL)} caracteres)" in log
    assert "HTTP 200" in log
    assert "classificação: reclamacao / alta" in log
    # ...e o que é sensível, não
    for proibido in ("Maria", "123.456.789-00", "quebrado", CHAVE, "endereco-interno", "Pedir fotos"):
        assert proibido not in log


def test_erro_mostra_mensagem_clara_e_sai_com_codigo_1(ambiente, monkeypatch, capsys):
    with patch(POST, side_effect=requests.exceptions.ConnectionError()):
        with pytest.raises(SystemExit) as saida:
            rodar(monkeypatch, MENSAGEM_SENSIVEL)
    assert saida.value.code == 1
    erro = capsys.readouterr().err
    assert erro.startswith("Erro: Não foi possível conectar ao LLM")
    assert "Traceback" not in erro
    log = ambiente.read_text(encoding="utf-8")
    assert "falha (LLMIndisponivel)" in log
    assert "Maria" not in log and CHAVE not in log


def test_configuracao_ausente_nao_chama_o_llm(monkeypatch, capsys):
    """Sem LLM_URL/LLM_MODEL, o programa para antes de qualquer chamada de rede."""
    with patch(POST) as post:
        with pytest.raises(SystemExit) as saida:
            rodar(monkeypatch, "teste")
    assert saida.value.code == 1
    assert "LLM_URL" in capsys.readouterr().err
    post.assert_not_called()


def test_log_no_terminal_quando_log_arquivo_vazio(ambiente, monkeypatch, capsys):
    """Como na plataforma Devel: sem LOG_ARQUIVO, os logs vão para a saída de erros."""
    monkeypatch.setenv("LOG_ARQUIVO", "")
    with patch(POST, return_value=resposta_ollama(CLASSIFICACAO_VALIDA)):
        rodar(monkeypatch, MENSAGEM_SENSIVEL)
    erros = capsys.readouterr().err
    assert "classificação: reclamacao / alta" in erros
    assert "Maria" not in erros and CHAVE not in erros


def test_nivel_de_log_invalido(ambiente, monkeypatch, capsys):
    monkeypatch.setenv("LOG_NIVEL", "TUDO")
    with pytest.raises(SystemExit):
        rodar(monkeypatch, "teste")
    assert "LOG_NIVEL" in capsys.readouterr().err
