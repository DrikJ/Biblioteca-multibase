"""Esquemas de entrada (validación con Pydantic).

*Create  -> cuerpo de POST.
*Update  -> cuerpo de PATCH: todos los campos son opcionales, pero si se envían
            no pueden ser null en los campos obligatorios.
"""
from datetime import date
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


CORREO = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

# ----------------------------------------------------------------------- MySQL


class AutorCreate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"nombre": "Juan Rulfo", "nacionalidad": "Mexicana", "fecha_nacimiento": "1917-05-16"}]})

    nombre: str = Field(min_length=1, max_length=100)
    nacionalidad: Optional[str] = Field(default=None, max_length=50)
    fecha_nacimiento: Optional[date] = None


class AutorUpdate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"nacionalidad": "Mexicana"}]})

    nombre: str = Field(default=None, min_length=1, max_length=100)
    nacionalidad: Optional[str] = Field(default=None, max_length=50)
    fecha_nacimiento: Optional[date] = None


class LibroCreate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"titulo": "Pedro Páramo", "isbn": "9786071612335", "id_autor": 1, "anio": 1955, "precio": 199.0}]})

    titulo: str = Field(min_length=1, max_length=150)
    isbn: Optional[str] = Field(default=None, min_length=5, max_length=20)
    id_autor: int = Field(ge=1)
    anio: Optional[int] = Field(default=None, ge=0, le=2100)
    precio: Optional[float] = Field(default=None, ge=0)


class LibroUpdate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"precio": 249.0}]})

    titulo: str = Field(default=None, min_length=1, max_length=150)
    isbn: Optional[str] = Field(default=None, min_length=5, max_length=20)
    id_autor: int = Field(default=None, ge=1)
    anio: Optional[int] = Field(default=None, ge=0, le=2100)
    precio: Optional[float] = Field(default=None, ge=0)


class SocioCreate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"nombre": "María López", "correo": "maria@example.com", "telefono": "3121112233", "fecha_alta": "2026-12-16"}]})

    nombre: str = Field(min_length=1, max_length=100)
    correo: Optional[str] = Field(default=None, pattern=CORREO, max_length=120)
    telefono: Optional[str] = Field(default=None, max_length=20)
    fecha_alta: Optional[date] = None


class SocioUpdate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"telefono": "3129998877"}]})

    nombre: str = Field(default=None, min_length=1, max_length=100)
    correo: Optional[str] = Field(default=None, pattern=CORREO, max_length=120)
    telefono: Optional[str] = Field(default=None, max_length=20)
    fecha_alta: date = Field(default=None)


class PrestamoCreate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"id_libro": 1, "id_socio": 1, "fecha_prestamo": "2026-12-16"}]})

    id_libro: int = Field(ge=1)
    id_socio: int = Field(ge=1)
    fecha_prestamo: Optional[date] = None


class PrestamoUpdate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"fecha_devolucion": "2026-12-23"}]})

    fecha_prestamo: date = Field(default=None)
    fecha_devolucion: Optional[date] = None


# --------------------------------------------------------------------- MongoDB


class ResenaCreate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"id_libro": 1, "id_socio": 1, "calificacion": 5, "comentario": "Una obra maestra.", "etiquetas": ["clásico", "novela"]}]})

    id_libro: int = Field(ge=1)
    id_socio: int = Field(ge=1)
    calificacion: int = Field(ge=1, le=5)
    comentario: Optional[str] = Field(default=None, max_length=500)
    etiquetas: List[str] = Field(default_factory=list, max_length=10)


class ResenaUpdate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"calificacion": 4, "comentario": "Muy bueno."}]})

    calificacion: int = Field(default=None, ge=1, le=5)
    comentario: Optional[str] = Field(default=None, max_length=500)
    etiquetas: List[str] = Field(default=None, max_length=10)


class EventoCreate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"titulo": "Club de lectura", "descripcion": "Comentamos Pedro Páramo", "fecha": "2026-12-20", "cupo": 20, "lugar": "Sala 2"}]})

    titulo: str = Field(min_length=1, max_length=150)
    descripcion: Optional[str] = Field(default=None, max_length=500)
    fecha: date
    cupo: int = Field(ge=1)
    lugar: Optional[str] = Field(default=None, max_length=100)


class EventoUpdate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"cupo": 25}]})

    titulo: str = Field(default=None, min_length=1, max_length=150)
    descripcion: Optional[str] = Field(default=None, max_length=500)
    fecha: date = Field(default=None)
    cupo: int = Field(default=None, ge=1)
    lugar: Optional[str] = Field(default=None, max_length=100)


# ----------------------------------------------------------------------- Redis

EstadoReserva = Literal["pendiente", "cumplida", "cancelada"]


class ReservaCreate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"id_libro": 1, "id_socio": 2, "fecha_reserva": "2026-12-16"}]})

    id_libro: int = Field(ge=1)
    id_socio: int = Field(ge=1)
    estado: EstadoReserva = "pendiente"
    fecha_reserva: Optional[date] = None


class ReservaUpdate(_Base):
    model_config = ConfigDict(json_schema_extra={"examples": [{"estado": "cumplida"}]})

    estado: EstadoReserva = Field(default=None)
