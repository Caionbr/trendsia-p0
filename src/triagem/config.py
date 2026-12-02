"""Leitura e validação da configuração.

Os valores vêm de variáveis de ambiente. Localmente, elas são lidas do arquivo
.env; na plataforma Devel, são definidas no portal. Nenhum valor fica no código.
"""

import os
import re
from dataclasses import dataclass

from dotenv import load_dotenv

from triagem.erros import ConfiguracaoInvalida

# Duração aceita pelo Ollama em "keep_alive": número de segundos ou número com unidade (s, m, h)
_DURACAO = re.compile(r"^-?\d+(\.\d+)?(s|m|h)?$")


@dataclass(frozen=True)
class Config:
    """Configuração já validada. frozen=True impede que ela seja alterada depois."""

    url: str
    modelo: str
    timeout: float
    verificar_ssl: bool
    api_key: str | None
    # Parâmetros de geração do LLM (None = não enviar e usar o padrão do Ollama)
    temperatura: float | None = None
    max_tokens: int | None = None
    seed: int | None = None
    keep_alive: str | int | None = None

    def resumo_para_log(self) -> str:
        """Resumo seguro para os logs: sem a URL (pode ser um endereço interno) e sem a chave."""
        return (
            f"modelo={self.modelo} timeout={self.timeout:g}s temperatura={self.temperatura} "
            f"max_tokens={self.max_tokens} seed={self.seed} keep_alive={self.keep_alive} "
            f"verificar_ssl={self.verificar_ssl} chave={'sim' if self.api_key else 'não'}"
        )


def carregar_config() -> Config:
    """Lê as variáveis de ambiente, valida cada uma e devolve um Config."""
    load_dotenv()
    return Config(
        url=_ler_url(),
        modelo=_ler_obrigatoria("LLM_MODEL"),
        timeout=_ler_timeout(),
        verificar_ssl=_ler_verificar_ssl(),
        api_key=os.getenv("LLM_API_KEY", "").strip() or None,
        temperatura=_ler_numero("LLM_TEMPERATURE", float, minimo=0, maximo=2),
        max_tokens=_ler_numero("LLM_MAX_TOKENS", int, minimo=1),
        seed=_ler_numero("LLM_SEED", int),
        keep_alive=_ler_keep_alive(),
    )


def _ler_obrigatoria(nome: str) -> str:
    """Devolve o valor de uma variável que não pode faltar."""
    valor = os.getenv(nome, "").strip()
    if not valor:
        raise ConfiguracaoInvalida(
            f"A variável {nome} não está definida. "
            "Copie o .env.example para .env e preencha os valores."
        )
    return valor


def _ler_url() -> str:
    url = _ler_obrigatoria("LLM_URL").rstrip("/")
    if not url.startswith(("http://", "https://")):
        raise ConfiguracaoInvalida("LLM_URL deve começar com http:// ou https://.")
    return url


def _ler_timeout() -> float:
    texto = os.getenv("LLM_TIMEOUT", "300").strip()
    try:
        timeout = float(texto)
    except ValueError:
        timeout = 0
    if timeout <= 0:
        raise ConfiguracaoInvalida("LLM_TIMEOUT deve ser um número de segundos maior que zero (ex.: 300).")
    return timeout


def _ler_verificar_ssl() -> bool:
    texto = os.getenv("LLM_VERIFY_SSL", "true").strip().lower()
    if texto not in ("true", "false"):
        raise ConfiguracaoInvalida("LLM_VERIFY_SSL deve ser true ou false.")
    return texto == "true"


def _ler_numero(nome: str, tipo, minimo=None, maximo=None):
    """Lê uma variável numérica opcional. Vazia ou ausente devolve None (não é enviada ao LLM)."""
    texto = os.getenv(nome, "").strip()
    if not texto:
        return None
    try:
        valor = tipo(texto)
    except ValueError:
        tipo_texto = "um número inteiro" if tipo is int else "um número"
        raise ConfiguracaoInvalida(f"{nome} deve ser {tipo_texto}.") from None
    if (minimo is not None and valor < minimo) or (maximo is not None and valor > maximo):
        faixa = f"entre {minimo} e {maximo}" if maximo is not None else f"maior ou igual a {minimo}"
        raise ConfiguracaoInvalida(f"{nome} deve ser {faixa}.")
    return valor


def _ler_keep_alive() -> str | int | None:
    """Tempo que o modelo fica carregado na memória após a chamada (ex.: 10m, 1h, 300)."""
    texto = os.getenv("LLM_KEEP_ALIVE", "").strip()
    if not texto:
        return None
    if not _DURACAO.match(texto):
        raise ConfiguracaoInvalida("LLM_KEEP_ALIVE deve ser uma duração como 10m, 1h ou 300 (segundos).")
    # Sem unidade, o Ollama espera um número (segundos), e não um texto
    return int(float(texto)) if texto[-1].isdigit() else texto
