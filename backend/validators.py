"""Validadores de entrada. Se aplican en el servidor, nunca solo en la interfaz."""
import re

from django.core.exceptions import ValidationError

# Lista blanca con fullmatch (no "$": acepta un salto de línea final). Rechaza todo lo demás.
_RUT_RE = re.compile(r"(\d{1,2})\.?(\d{3})\.?(\d{3})-?([\dkK])")
_ROL_RE = re.compile(r"[A-Z0-9]{1,6}-[A-Z0-9]{1,8}")


def _digito_verificador(cuerpo: str) -> str:
    """Módulo 11 con serie 2..7 sobre el cuerpo del RUT."""
    suma = 0
    factor = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def validar_rut_chileno(valor: str) -> str:
    """Devuelve el RUT normalizado (12345678-5) o lanza ValidationError."""
    if not isinstance(valor, str):
        raise ValidationError("RUT inválido.")
    coincidencia = _RUT_RE.fullmatch(valor)
    if not coincidencia:
        raise ValidationError("RUT inválido.")
    cuerpo = "".join(coincidencia.group(1, 2, 3))
    dv = coincidencia.group(4).upper()
    if _digito_verificador(cuerpo) != dv:
        raise ValidationError("RUT inválido.")
    return f"{int(cuerpo)}-{dv}"


def validar_rol_patente(valor: str) -> str:
    """Rol de patente: letras mayúsculas y dígitos separados por un guion (ej. 1234-ABC)."""
    if not isinstance(valor, str) or not _ROL_RE.fullmatch(valor):
        raise ValidationError("Rol de patente inválido.")
    return valor
