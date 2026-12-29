from django.urls import include, path

from apps.empresas.views import painel
from config.views import saude

urlpatterns = [
    path("saude/", saude, name="saude"),
    path("", painel, name="painel"),
    path("contas/", include("apps.contas.urls")),
    path("empresas/", include("apps.empresas.urls")),
    path("ingredientes/", include("apps.ingredientes.urls")),
    path("estoque/", include("apps.estoque.urls")),
    path("receitas/", include("apps.receitas.urls")),
    path("simulador/", include("apps.simulador.urls")),
    path("compras/", include("apps.compras.urls")),
]
