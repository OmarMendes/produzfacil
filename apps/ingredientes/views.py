from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.empresas.decorators import empresa_required

from .forms import IngredienteForm
from .models import Ingrediente


@empresa_required
def lista(request):
    return render(request, "ingredientes/lista.html", {"ingredientes": Ingrediente.objects.all()})


@empresa_required
def criar(request):
    form = IngredienteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ingrediente cadastrado.")
        return redirect("ingredientes:lista")
    return render(request, "ingredientes/form.html", {"form": form, "titulo": "Novo ingrediente"})


@empresa_required
def editar(request, pk):
    ingrediente = get_object_or_404(Ingrediente.objects, pk=pk)  # 404 se for de outra empresa
    form = IngredienteForm(request.POST or None, instance=ingrediente)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ingrediente atualizado.")
        return redirect("ingredientes:lista")
    return render(request, "ingredientes/form.html", {"form": form, "titulo": "Editar ingrediente"})


@empresa_required
@require_POST
def excluir(request, pk):
    ingrediente = get_object_or_404(Ingrediente.objects, pk=pk)
    ingrediente.delete()
    messages.success(request, "Ingrediente excluído.")
    return redirect("ingredientes:lista")
