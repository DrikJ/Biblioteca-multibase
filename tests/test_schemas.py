import pytest
from pydantic import ValidationError

from app import schemas as s


def test_patch_parcial_solo_devuelve_lo_enviado():
    assert s.AutorUpdate(nombre="X").model_dump(exclude_unset=True) == {"nombre": "X"}


def test_null_en_campo_obligatorio_se_rechaza():
    with pytest.raises(ValidationError):
        s.AutorUpdate(nombre=None)


def test_campos_extra_se_rechazan():
    with pytest.raises(ValidationError):
        s.LibroCreate(titulo="A", id_autor=1, disponible=False)


def test_calificacion_fuera_de_rango():
    with pytest.raises(ValidationError):
        s.ResenaCreate(id_libro=1, id_socio=1, calificacion=6)


def test_correo_invalido():
    with pytest.raises(ValidationError):
        s.SocioCreate(nombre="A", correo="mal")


def test_estado_reserva_invalido():
    with pytest.raises(ValidationError):
        s.ReservaUpdate(estado="otro")
