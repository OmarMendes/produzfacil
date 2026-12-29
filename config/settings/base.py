import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def env(nome, padrao=None):
    return os.environ.get(nome, padrao)


SECRET_KEY = env("DJANGO_SECRET_KEY", "inseguro-somente-desenvolvimento")
DEBUG = False
ALLOWED_HOSTS = [h for h in env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.contas",
    "apps.empresas",
    "apps.ingredientes",
    "apps.estoque",
    "apps.receitas",
    "apps.simulador",
    "apps.compras",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # arquivos estáticos sem servidor extra
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "apps.empresas.middleware.EmpresaMiddleware",  # depois da autenticação
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]


def _banco(usuario, senha):
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", "produzfacil"),
        "USER": usuario,
        "PASSWORD": senha,
        "HOST": env("DB_HOST", "localhost"),
        "PORT": env("DB_PORT", "5433"),
    }


# "default": usuário da aplicação (não é dono, não é superusuário, sujeito ao RLS).
# "owner":   dono das tabelas; SÓ para migrações (manage.py migrate --database=owner).
DATABASES = {
    "default": _banco(env("DB_APP_USER", "produzfacil_app"), env("DB_APP_PASSWORD", "")),
    "owner": _banco(env("DB_OWNER_USER", "produzfacil_owner"), env("DB_OWNER_PASSWORD", "")),
}

AUTH_USER_MODEL = "contas.Usuario"
LOGIN_URL = "contas:entrar"
LOGIN_REDIRECT_URL = "painel"
LOGOUT_REDIRECT_URL = "contas:entrar"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Cookies com nome próprio: no localhost os cookies são compartilhados entre portas,
# e outro projeto Django local poderia sobrescrever "csrftoken"/"sessionid".
CSRF_COOKIE_NAME = "produzfacil_csrf"
SESSION_COOKIE_NAME = "produzfacil_sessao"

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"  # destino do collectstatic (imagem Docker)
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
