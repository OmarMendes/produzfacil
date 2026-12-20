from django.urls import path

from . import views

app_name = "empresas"
urlpatterns = [path("escolher/", views.selecionar, name="selecionar")]
