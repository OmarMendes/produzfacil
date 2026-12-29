from django.db import connection
from django.http import HttpResponse


def saude(request):
    """Healthcheck: 200 se o app responde e o banco aceita uma consulta; 503 caso contrário."""
    try:
        with connection.cursor() as c:
            c.execute("SELECT 1")
    except Exception:
        return HttpResponse("banco indisponível", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
