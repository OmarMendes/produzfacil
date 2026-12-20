from django.db import transaction

from .contexto import SESSAO_EMPRESA, definir_contexto, limpar_contexto
from .models import UsuarioEmpresa


class EmpresaMiddleware:
    """Uma transação por requisição; define usuário e empresa para o RLS.

    A empresa ativa vem da sessão e é revalidada contra os vínculos a cada
    requisição: um id adulterado na sessão não dá acesso a outra empresa.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        with transaction.atomic():
            request.empresa = None
            request.vinculo = None
            request.vinculos = []
            try:
                usuario = request.user
                if usuario.is_authenticated:
                    definir_contexto(usuario.pk, None)
                    vinculos = list(
                        UsuarioEmpresa.objects.filter(usuario=usuario, ativo=True)
                        .select_related("empresa")
                        .order_by("empresa__nome")
                    )
                    request.vinculos = vinculos
                    escolhido = request.session.get(SESSAO_EMPRESA)
                    vinculo = next((v for v in vinculos if v.empresa_id == escolhido), None)
                    if vinculo is None and len(vinculos) == 1:
                        vinculo = vinculos[0]
                    if vinculo is not None:
                        request.vinculo = vinculo
                        request.empresa = vinculo.empresa
                        definir_contexto(usuario.pk, vinculo.empresa_id)
                response = self.get_response(request)
            finally:
                limpar_contexto()
            if response.status_code >= 500:
                transaction.set_rollback(True)
        return response
