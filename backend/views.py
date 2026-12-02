"""Vistas. La identidad sale de la sesión autenticada, nunca de datos que envía el cliente."""
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import PatenteComercialPublica
from .validators import validar_rol_patente


@require_GET
def consultar_detalle_patente(request, rol_patente: str):
    # Autenticación: sin sesión válida no hay consulta (401, sin redirección)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Autenticación requerida."}, status=401)

    # Validación de entrada en el servidor (lista blanca)
    try:
        rol_valido = validar_rol_patente(rol_patente)
    except ValidationError:
        return JsonResponse({"error": "Rol de patente inválido."}, status=400)

    try:
        patente = PatenteComercialPublica.objects.select_related("contribuyente").get(
            rol_patente=rol_valido
        )
    except PatenteComercialPublica.DoesNotExist:
        return JsonResponse({"error": "Patente no encontrada."}, status=404)

    # Control de acceso a nivel de objeto (OWASP A01 / IDOR-BOLA): solo el titular consulta
    contribuyente = getattr(request.user, "contribuyente", None)
    if contribuyente is None or patente.contribuyente_id != contribuyente.pk:
        return JsonResponse(
            {"error": "Acceso denegado: no tiene permisos sobre este registro."}, status=403
        )

    # Minimización de datos (Ley 21.719): no se devuelven RUT, correo ni domicilio
    return JsonResponse(
        {
            "rol_patente": patente.rol_patente,
            "giro_comercial": patente.giro_comercial,
            "estado_vigencia": patente.estado_vigencia,
        },
        status=200,
    )
