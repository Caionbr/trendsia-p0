"""Configuração dos registros (logs) da execução.

Os logs ajudam a entender o que aconteceu (configuração usada, tempo de resposta,
classificação, tipo de erro) e NUNCA guardam o texto da mensagem, o resumo, a ação
sugerida, a chave de acesso ou a URL do LLM.

- LOG_ARQUIVO: caminho do arquivo de log. Vazio = escrever no terminal (saída de erros),
  que é o que aparece em "Logs" na plataforma Devel.
- LOG_NIVEL: DEBUG, INFO (padrão), WARNING ou ERROR.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from triagem.erros import ConfiguracaoInvalida

NIVEIS = ("DEBUG", "INFO", "WARNING", "ERROR")
FORMATO = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"

# Logger "pai" de todos os módulos do pacote (triagem.config, triagem.cliente_llm...).
# O NullHandler evita que o Python imprima avisos de log quando ninguém configurou os logs.
logger_do_pacote = logging.getLogger("triagem")
logger_do_pacote.addHandler(logging.NullHandler())


def configurar_registro() -> None:
    """Define o nível e o destino (arquivo ou terminal) dos logs a partir das variáveis de ambiente."""
    load_dotenv()
    nivel = os.getenv("LOG_NIVEL", "INFO").strip().upper() or "INFO"
    if nivel not in NIVEIS:
        raise ConfiguracaoInvalida(f"LOG_NIVEL deve ser um destes: {', '.join(NIVEIS)}.")

    arquivo = os.getenv("LOG_ARQUIVO", "").strip()
    if arquivo:
        Path(arquivo).parent.mkdir(parents=True, exist_ok=True)
        destino = logging.FileHandler(arquivo, encoding="utf-8")
    else:
        destino = logging.StreamHandler()  # saída de erros (stderr)
    destino.setFormatter(logging.Formatter(FORMATO, datefmt="%Y-%m-%d %H:%M:%S"))

    # Remove destinos de uma configuração anterior (ex.: em testes) antes de adicionar o novo
    for antigo in list(logger_do_pacote.handlers):
        if not isinstance(antigo, logging.NullHandler):
            logger_do_pacote.removeHandler(antigo)
            antigo.close()
    logger_do_pacote.addHandler(destino)
    logger_do_pacote.setLevel(nivel)
