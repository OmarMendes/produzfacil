from django.urls import path

from . import views

app_name = "ingredientes"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("novo/", views.criar, name="criar"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/excluir/", views.excluir, name="excluir"),
    path("<int:pk>/embalagens/", views.embalagens, name="embalagens"),
    path("<int:pk>/embalagens/<int:emb_pk>/remover/", views.remover_embalagem, name="remover_embalagem"),
]
