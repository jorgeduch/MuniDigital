"""Pruebas de seguridad: validación de entradas, control de acceso (IDOR/BOLA) y minimización de datos."""
import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from backend.models import ContribuyentePrivado, PatenteComercialPublica
from backend.validators import validar_rol_patente, validar_rut_chileno

RUT_A = "12345678-5"
RUT_B = "11111111-1"


# ---------- Validadores ----------

@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("12345678-5", "12345678-5"),
        ("12.345.678-5", "12345678-5"),
        ("7654321-6", "7654321-6"),
        ("10000013-K", "10000013-K"),
        ("10000013-k", "10000013-K"),
        ("10000004-0", "10000004-0"),
    ],
)
def test_rut_valido_se_normaliza(entrada, esperado):
    assert validar_rut_chileno(entrada) == esperado


@pytest.mark.parametrize("rut", ["12345678-4", "12345678-6", "11111111-2", "10000013-1"])
def test_rut_con_digito_verificador_alterado_se_rechaza(rut):
    with pytest.raises(ValidationError):
        validar_rut_chileno(rut)


@pytest.mark.parametrize(
    "rut",
    [
        "12345678-5' OR '1'='1",
        "12345678-5; DROP TABLE backend_contribuyenteprivado;--",
        "' OR 1=1 --",
        "12345678-5\n",
        "",
        "abc",
        None,
        12345678,
    ],
)
def test_rut_con_inyeccion_o_basura_se_rechaza(rut):
    with pytest.raises(ValidationError):
        validar_rut_chileno(rut)


@pytest.mark.parametrize("rol", ["1234-ABC", "A1-B2", "0001-LOCAL01"])
def test_rol_patente_valido(rol):
    assert validar_rol_patente(rol) == rol


@pytest.mark.parametrize(
    "rol",
    [
        "<script>alert(1)</script>",
        "1234-ABC<img src=x onerror=alert(1)>",
        "1234-ABC' OR '1'='1",
        "../../etc/passwd",
        "1234-abc",
        "1234-ABC\n",
        "1234",
        "",
        None,
    ],
)
def test_rol_patente_con_xss_o_inyeccion_se_rechaza(rol):
    with pytest.raises(ValidationError):
        validar_rol_patente(rol)


# ---------- Vista: autenticación y control de acceso ----------

@pytest.fixture
def datos(db):
    User = get_user_model()
    usuario_a = User.objects.create_user("vecino_a", password="x" * 20)
    usuario_b = User.objects.create_user("vecino_b", password="y" * 20)
    contribuyente_a = ContribuyentePrivado.objects.create(
        usuario=usuario_a, rut=RUT_A, nombre_completo="Vecino A",
        correo_electronico="a@ejemplo.test", direccion_domicilio="Calle 1",
    )
    contribuyente_b = ContribuyentePrivado.objects.create(
        usuario=usuario_b, rut=RUT_B, nombre_completo="Vecino B",
        correo_electronico="b@ejemplo.test", direccion_domicilio="Calle 2",
    )
    PatenteComercialPublica.objects.create(
        rol_patente="1234-ABC", contribuyente=contribuyente_a, giro_comercial="Almacén"
    )
    PatenteComercialPublica.objects.create(
        rol_patente="9999-XYZ", contribuyente=contribuyente_b, giro_comercial="Panadería"
    )
    return usuario_a, usuario_b


def test_sin_sesion_responde_401(client, datos):
    respuesta = client.get("/api/patentes/1234-ABC/")
    assert respuesta.status_code == 401


def test_titular_consulta_su_patente(client, datos):
    client.force_login(datos[0])
    respuesta = client.get("/api/patentes/1234-ABC/")
    assert respuesta.status_code == 200
    assert respuesta.json()["giro_comercial"] == "Almacén"


def test_respuesta_no_expone_datos_personales(client, datos):
    client.force_login(datos[0])
    cuerpo = client.get("/api/patentes/1234-ABC/").content.decode()
    for dato in (RUT_A, "a@ejemplo.test", "Calle 1", "Vecino A"):
        assert dato not in cuerpo


def test_idor_patente_ajena_responde_403(client, datos):
    client.force_login(datos[0])
    respuesta = client.get("/api/patentes/9999-XYZ/")
    assert respuesta.status_code == 403
    assert "Panadería" not in respuesta.content.decode()


def test_cabecera_x_authenticated_rut_no_permite_suplantar(client, datos):
    """La identidad viene de la sesión: una cabecera del cliente no debe cambiar el resultado."""
    client.force_login(datos[0])
    respuesta = client.get("/api/patentes/9999-XYZ/", HTTP_X_AUTHENTICATED_RUT=RUT_B)
    assert respuesta.status_code == 403


def test_usuario_sin_contribuyente_responde_403(client, datos, django_user_model):
    huerfano = django_user_model.objects.create_user("sin_perfil", password="z" * 20)
    client.force_login(huerfano)
    assert client.get("/api/patentes/1234-ABC/").status_code == 403


def test_patente_inexistente_responde_404_no_500(client, datos):
    client.force_login(datos[0])
    assert client.get("/api/patentes/0000-NOEXISTE/").status_code == 404


@pytest.mark.parametrize(
    "ruta, estado",
    [
        ("/api/patentes/%3Cscript%3Ealert(1)%3C/script%3E/", 404),  # el "/" interno no enruta
        ("/api/patentes/%3Cscript%3Ealert(1)%3C%5Cscript%3E/", 400),
        ("/api/patentes/1234-ABC'%20OR%20'1'='1/", 400),
        ("/api/patentes/1234-abc/", 400),
    ],
)
def test_rol_malicioso_se_rechaza_y_no_se_refleja(client, datos, ruta, estado):
    client.force_login(datos[0])
    respuesta = client.get(ruta)
    assert respuesta.status_code == estado
    assert "<script>" not in respuesta.content.decode()


def test_metodo_distinto_de_get_responde_405(client, datos):
    client.force_login(datos[0])
    assert client.post("/api/patentes/1234-ABC/").status_code == 405
