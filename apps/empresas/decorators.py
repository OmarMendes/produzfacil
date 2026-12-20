from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def empresa_required(view):
    """Exige login e uma empresa ativa; senão manda escolher."""

    @wraps(view)
    @login_required
    def interna(request, *args, **kwargs):
        if request.empresa is None:
            return redirect("empresas:selecionar")
        return view(request, *args, **kwargs)

    return interna


def dono_required(view):
    """Exige empresa ativa e perfil de dono (D10/D19). Funcionário recebe 403."""

    @wraps(view)
    @empresa_required
    def interna(request, *args, **kwargs):
        if not request.vinculo.eh_dono:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return interna
