from .desenvolvimento import *  # noqa: F401,F403
from .desenvolvimento import DATABASES

# Mesmo servidor, banco separado (criado pelo script de init do Docker).
for _cfg in DATABASES.values():
    _cfg["NAME"] = f"{_cfg['NAME']}_test"

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
