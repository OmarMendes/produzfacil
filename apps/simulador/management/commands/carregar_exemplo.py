from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.contas.models import Usuario
from apps.empresas.contexto import contexto
from apps.empresas.models import UsuarioEmpresa
from apps.simulador import exemplo


class Command(BaseCommand):
    help = "Carrega a coxinha e o risole do documento (com estoque, embalagens e preços de exemplo) na fábrica de um dono."

    def add_arguments(self, parser):
        parser.add_argument("email", help="E-mail do dono da fábrica")

    def handle(self, *args, email, **opcoes):
        try:
            usuario = Usuario.objects.get(email=email.lower())
        except Usuario.DoesNotExist:
            raise CommandError(f"Usuário {email} não encontrado. Cadastre-se pelo site primeiro.")
        with transaction.atomic():
            with contexto(usuario.pk, None):
                vinculos = list(UsuarioEmpresa.objects.filter(usuario=usuario, perfil="dono", ativo=True))
            if len(vinculos) != 1:
                raise CommandError("O usuário precisa ser dono de exatamente uma fábrica para este comando.")
            with contexto(usuario.pk, vinculos[0].empresa_id):
                try:
                    exemplo.carregar(usuario)
                except exemplo.ExemploJaCarregado as e:
                    raise CommandError(str(e))
        self.stdout.write(self.style.SUCCESS("Exemplo carregado: coxinha, risole, estoque e embalagens."))
