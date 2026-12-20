"""Erros do motor de cálculo."""


class ErroMotor(Exception):
    """Base dos erros do motor."""


class CicloDeReceita(ErroMotor):
    """Uma receita depende dela mesma, direta ou indiretamente."""


class ConversaoAusente(ErroMotor):
    """Conversão impossível: unidade desconhecida ou fator não informado."""
