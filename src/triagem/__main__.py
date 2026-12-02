"""Ponto de entrada: python -m triagem "mensagem do cliente".

Este arquivo só organiza o fluxo. Cada etapa fica no seu próprio módulo:
registro → configuração → entrada → prompt → chamada ao LLM → validação → saída.
"""

import logging
import sys
import time

from triagem.cliente_llm import chamar_llm
from triagem.config import carregar_config
from triagem.entrada import obter_mensagem
from triagem.erros import TriagemErro
from triagem.parser import Classificacao, interpretar_resposta
from triagem.prompt import montar_mensagens
from triagem.registro import configurar_registro
from triagem.saida import mostrar_erro, mostrar_resultado

log = logging.getLogger("triagem.principal")


def executar(argumentos: list[str]) -> None:
    """Executa o fluxo completo de triagem de uma mensagem."""
    config = carregar_config()
    log.info("configuração carregada: %s", config.resumo_para_log())
    mensagem = obter_mensagem(argumentos)
    # Só o tamanho: o texto da mensagem pode ter dados pessoais e nunca vai para o log
    log.info("mensagem recebida (%d caracteres)", len(mensagem))
    mensagens = montar_mensagens(mensagem)
    # O esquema JSON da Classificacao faz o Ollama gerar apenas respostas nesse formato
    texto = chamar_llm(config, mensagens, formato=Classificacao.model_json_schema())
    classificacao = interpretar_resposta(texto)
    log.info("classificação: %s / %s", classificacao.categoria, classificacao.urgencia)
    mostrar_resultado(classificacao)


def main() -> None:
    inicio = time.perf_counter()
    try:
        configurar_registro()
        log.info("início da triagem")
        executar(sys.argv[1:])
        log.info("concluído em %.1f s", time.perf_counter() - inicio)
    except TriagemErro as erro:
        # Só o tipo e a mensagem do nosso erro (que nunca contém dados do cliente)
        log.error("falha (%s): %s", type(erro).__name__, erro)
        mostrar_erro(erro)
        sys.exit(1)
    except KeyboardInterrupt:
        log.warning("execução interrompida pelo usuário")
        mostrar_erro("execução interrompida pelo usuário.")
        sys.exit(130)


if __name__ == "__main__":
    main()
