"""Modelos. Los datos personales (Ley 21.719) viven separados de los datos comerciales públicos."""
from django.conf import settings
from django.db import models

from .validators import validar_rol_patente, validar_rut_chileno


class ContribuyentePrivado(models.Model):
    """Identidad civil del vecino. Nunca se expone en consultas abiertas."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="contribuyente"
    )
    rut = models.CharField(
        max_length=12, unique=True, db_index=True, validators=[validar_rut_chileno]
    )
    nombre_completo = models.CharField(max_length=150)
    correo_electronico = models.EmailField()
    direccion_domicilio = models.CharField(max_length=255)

    def __str__(self) -> str:
        return f"Contribuyente {self.pk}"  # no se imprime el RUT en logs


class PatenteComercialPublica(models.Model):
    """Antecedentes comerciales de la patente, sin datos personales."""

    rol_patente = models.CharField(
        max_length=20, unique=True, validators=[validar_rol_patente]
    )
    contribuyente = models.ForeignKey(ContribuyentePrivado, on_delete=models.PROTECT)
    giro_comercial = models.CharField(max_length=200)
    estado_vigencia = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.rol_patente
