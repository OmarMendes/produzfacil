# ProduzFácil — imagem de produção (Python 3.13, gunicorn, WhiteNoise).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings.producao

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Gera os estáticos com hash no nome. A chave abaixo existe só durante este comando
# (o settings de produção exige uma); a real vem das variáveis de ambiente em execução.
RUN DJANGO_SECRET_KEY=chave-apenas-para-o-build python manage.py collectstatic --noinput \
    && useradd --system --no-create-home app \
    && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/saude/', timeout=4)" || exit 1

# 2 processos: cabem na memória disponível (veja docs/DEPLOY_EASYPANEL.md). Ajuste com WEB_CONCURRENCY.
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60", \
     "--max-requests", "1000", "--max-requests-jitter", "100", "--access-logfile", "-", "--error-logfile", "-"]
