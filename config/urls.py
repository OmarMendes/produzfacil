from django.urls import include, path

from apps.empresas.views import painel

urlpatterns = [
    path("", painel, name="painel"),
    path("contas/", include("apps.contas.urls")),
    path("empresas/", include("apps.empresas.urls")),
    path("ingredientes/", include("apps.ingredientes.urls")),
]
