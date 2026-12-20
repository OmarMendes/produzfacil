from functools import wraps

from django.contrib.auth.decorators import login_required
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
