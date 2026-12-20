from django.urls import path

from . import views

app_name = "estoque"
urlpatterns = [
    path("", views.visao, name="visao"),
    path("compra/", views.compra, name="compra"),
    path("contagem/", views.contagem, name="contagem"),
    path("<int:pk>/historico/", views.historico, name="historico"),
    path("movimento/<int:pk>/custo/", views.completar_custo, name="completar_custo"),
]
