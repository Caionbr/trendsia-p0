# Receita da imagem Docker para rodar a triagem na plataforma Devel (LLM institucional).
# O código é o mesmo da execução local; só a configuração muda (variáveis de ambiente).

# 1. Ponto de partida: um Linux mínimo que já vem com o Python 3.12
FROM python:3.12-slim

# 2. Pasta de trabalho dentro da imagem (equivale a um "cd /app")
WORKDIR /app

# 3. Copia só o que o programa e os testes precisam
COPY requirements.txt pyproject.toml ./
COPY src ./src
COPY tests ./tests

# 4. Instala as dependências e o pacote "triagem" (sem guardar cache, para a imagem ficar menor)
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir .

# 5. Valores padrão (o portal da plataforma pode sobrescrever qualquer um):
#    - ESPERA_LLM: segundos de espera antes de chamar o LLM, que liga junto com o container
#    - LOG_ARQUIVO vazio: os logs vão para o terminal, que é o que aparece em "Logs" no portal
#    - RODAR_TESTES=true: roda os testes automáticos (pytest) em vez da triagem
ENV ESPERA_LLM=120 \
    LOG_ARQUIVO="" \
    RODAR_TESTES=false

# 6. O que roda quando o container é iniciado
CMD ["sh", "-c", "if [ \"$RODAR_TESTES\" = \"true\" ]; then python -m pytest -v; else sleep \"$ESPERA_LLM\" && python -m triagem \"$MENSAGEM\"; fi"]
