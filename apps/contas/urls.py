from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "contas"
urlpatterns = [
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    path("sair/", LogoutView.as_view(), name="sair"),
    path("cadastro/", views.cadastro, name="cadastro"),
]
