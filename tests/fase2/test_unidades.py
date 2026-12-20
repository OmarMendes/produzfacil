from decimal import Decimal as D

import pytest
from django import forms

from apps.ingredientes.models import Ingrediente
from apps.ingredientes.unidades import exibir, para_base


def ing(unidade, densidade=None):
    return Ingrediente(nome="x", unidade_base=unidade, densidade=densidade)


def test_conversoes_basicas():
    assert para_base(ing("g"), D(2), "kg") == 2000
    assert para_base(ing("ml"), D("1.5"), "l") == 1500
    assert para_base(ing("un"), D(2), "dz") == 24


def test_peso_para_volume_exige_densidade():
    with pytest.raises(forms.ValidationError):
        para_base(ing("g"), D(1), "l")
    assert para_base(ing("g", D("0.5")), D(1), "l") == 500
    assert para_base(ing("ml", D("0.5")), D(500), "g") == 1000


def test_unidade_incompativel_com_contagem():
    with pytest.raises(forms.ValidationError):
        para_base(ing("un"), D(1), "kg")


def test_exibir():
    assert exibir(D(12500), "g") == "12,5 kg"
    assert exibir(D(500), "g") == "500 g"
    assert exibir(D(1500), "ml") == "1,5 L"
    assert exibir(D(1000), "g") == "1 kg"
