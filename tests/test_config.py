"""Testes do carregamento e da validação da configuração."""

import pytest

from triagem.config import carregar_config
from triagem.erros import ConfiguracaoInvalida


@pytest.fixture
def minimo(monkeypatch):
    """Só as duas variáveis obrigatórias."""
    monkeypatch.setenv("LLM_URL", "http://localhost:11434/")
    monkeypatch.setenv("LLM_MODEL", "modelo-teste")


def test_valores_padrao(minimo):
    config = carregar_config()
    assert config.url == "http://localhost:11434"  # a barra final é removida
    assert config.timeout == 300
    assert config.verificar_ssl is True
    assert config.api_key is None
    # Parâmetros de geração não configurados ficam como None (não são enviados)
    assert config.temperatura is None
    assert config.max_tokens is None
    assert config.seed is None
    assert config.keep_alive is None


@pytest.mark.parametrize("ausente", ["LLM_URL", "LLM_MODEL"])
def test_variavel_obrigatoria_ausente(minimo, monkeypatch, ausente):
    monkeypatch.delenv(ausente)
    with pytest.raises(ConfiguracaoInvalida, match=ausente):
        carregar_config()


@pytest.mark.parametrize(
    "nome, valor",
    [
        ("LLM_URL", "localhost:11434"),
        ("LLM_TIMEOUT", "abc"),
        ("LLM_TIMEOUT", "0"),
        ("LLM_VERIFY_SSL", "talvez"),
        ("LLM_TEMPERATURE", "quente"),
        ("LLM_TEMPERATURE", "5"),
        ("LLM_MAX_TOKENS", "0"),
        ("LLM_MAX_TOKENS", "12.5"),
        ("LLM_SEED", "abc"),
        ("LLM_KEEP_ALIVE", "dez minutos"),
    ],
)
def test_valor_invalido_e_recusado(minimo, monkeypatch, nome, valor):
    monkeypatch.setenv(nome, valor)
    with pytest.raises(ConfiguracaoInvalida, match=nome):
        carregar_config()


def test_parametros_de_geracao_sao_lidos(minimo, monkeypatch):
    monkeypatch.setenv("LLM_TEMPERATURE", "0")
    monkeypatch.setenv("LLM_MAX_TOKENS", "300")
    monkeypatch.setenv("LLM_SEED", "42")
    monkeypatch.setenv("LLM_KEEP_ALIVE", "10m")
    config = carregar_config()
    assert (config.temperatura, config.max_tokens, config.seed, config.keep_alive) == (0.0, 300, 42, "10m")


def test_keep_alive_sem_unidade_vira_numero_de_segundos(minimo, monkeypatch):
    monkeypatch.setenv("LLM_KEEP_ALIVE", "300")
    assert carregar_config().keep_alive == 300


def test_chave_vazia_vira_none_e_preenchida_e_lida(minimo, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "   ")
    assert carregar_config().api_key is None
    monkeypatch.setenv("LLM_API_KEY", "segredo")
    assert carregar_config().api_key == "segredo"


def test_resumo_para_log_nao_mostra_url_nem_chave(minimo, monkeypatch):
    monkeypatch.setenv("LLM_URL", "https://endereco-interno.exemplo:9001")
    monkeypatch.setenv("LLM_API_KEY", "segredo-123")
    resumo = carregar_config().resumo_para_log()
    assert "endereco-interno" not in resumo
    assert "segredo-123" not in resumo
    assert "chave=sim" in resumo
