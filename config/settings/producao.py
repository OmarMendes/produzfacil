from .base import *  # noqa: F401,F403
from .base import ALLOWED_HOSTS, SECRET_KEY, env

DEBUG = False
if SECRET_KEY.startswith("inseguro") or SECRET_KEY.startswith("troque"):
    raise RuntimeError("Defina DJANGO_SECRET_KEY em produção.")

# O healthcheck do contêiner chama o app por 127.0.0.1, sem passar pelo proxy.
ALLOWED_HOSTS = [*ALLOWED_HOSTS, "127.0.0.1", "localhost"]

# HTTPS é terminado pelo Traefik do Easypanel, que envia X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r"^saude/$"]  # o healthcheck interno é HTTP puro
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# Começa curto: erro de HTTPS no primeiro deploy não pode prender o navegador por um ano.
# Depois de confirmar que tudo funciona, suba DJANGO_HSTS_SECONDS para 31536000.
SECURE_HSTS_SECONDS = int(env("DJANGO_HSTS_SECONDS", "86400"))
# Precisa do esquema: https://produzfacil.exemplo.com.br
CSRF_TRUSTED_ORIGINS = [o for o in env("DJANGO_CSRF_ORIGINS", "").split(",") if o]

# Arquivos estáticos com hash no nome (cache longo no navegador), servidos pelo WhiteNoise.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# Erros e acessos vão para a saída padrão: aparecem em "Logs" do Easypanel.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simples": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simples"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {"django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False}},
}
