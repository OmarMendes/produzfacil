from django.contrib import messages
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.empresas.decorators import dono_required, empresa_required

from .forms import IngredienteForm
from .models import Ingrediente


@empresa_required
def lista(request):
    return render(
        request,
        "ingredientes/lista.html",
        {"ingredientes": Ingrediente.objects.select_related("origem")},
    )


@dono_required
def criar(request):
    form = IngredienteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ingrediente cadastrado.")
        return redirect("ingredientes:lista")
    return render(request, "ingredientes/form.html", {"form": form, "titulo": "Novo ingrediente"})


@dono_required
def editar(request, pk):
    ingrediente = get_object_or_404(Ingrediente.objects, pk=pk)  # 404 se for de outra empresa
    form = IngredienteForm(request.POST or None, instance=ingrediente)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ingrediente atualizado.")
        return redirect("ingredientes:lista")
    return render(request, "ingredientes/form.html", {"form": form, "titulo": "Editar ingrediente"})


@dono_required
@require_POST
def excluir(request, pk):
    ingrediente = get_object_or_404(Ingrediente.objects, pk=pk)
    try:
        ingrediente.delete()
    except ProtectedError:
        messages.error(
            request,
            "Este ingrediente tem estoque, receitas ou preparados ligados a ele e não pode ser excluído.",
        )
    else:
        messages.success(request, "Ingrediente excluído.")
    return redirect("ingredientes:lista")
