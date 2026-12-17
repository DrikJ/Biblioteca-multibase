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
    nombre: str = Field(min_length=1, max_length=100)
    nacionalidad: Optional[str] = Field(default=None, max_length=50)
    fecha_nacimiento: Optional[date] = None


class AutorUpdate(_Base):
    nombre: str = Field(default=None, min_length=1, max_length=100)
    nacionalidad: Optional[str] = Field(default=None, max_length=50)
    fecha_nacimiento: Optional[date] = None


class LibroCreate(_Base):
    titulo: str = Field(min_length=1, max_length=150)
    isbn: Optional[str] = Field(default=None, min_length=5, max_length=20)
    id_autor: int = Field(ge=1)
    anio: Optional[int] = Field(default=None, ge=0, le=2100)
    precio: Optional[float] = Field(default=None, ge=0)


class LibroUpdate(_Base):
    titulo: str = Field(default=None, min_length=1, max_length=150)
    isbn: Optional[str] = Field(default=None, min_length=5, max_length=20)
    id_autor: int = Field(default=None, ge=1)
    anio: Optional[int] = Field(default=None, ge=0, le=2100)
    precio: Optional[float] = Field(default=None, ge=0)


class SocioCreate(_Base):
    nombre: str = Field(min_length=1, max_length=100)
    correo: Optional[str] = Field(default=None, pattern=CORREO, max_length=120)
    telefono: Optional[str] = Field(default=None, max_length=20)
    fecha_alta: Optional[date] = None


class SocioUpdate(_Base):
    nombre: str = Field(default=None, min_length=1, max_length=100)
    correo: Optional[str] = Field(default=None, pattern=CORREO, max_length=120)
    telefono: Optional[str] = Field(default=None, max_length=20)
    fecha_alta: date = Field(default=None)


class PrestamoCreate(_Base):
    id_libro: int = Field(ge=1)
    id_socio: int = Field(ge=1)
    fecha_prestamo: Optional[date] = None


class PrestamoUpdate(_Base):
    fecha_prestamo: date = Field(default=None)
    fecha_devolucion: Optional[date] = None


# --------------------------------------------------------------------- MongoDB


class ResenaCreate(_Base):
    id_libro: int = Field(ge=1)
    id_socio: int = Field(ge=1)
    calificacion: int = Field(ge=1, le=5)
    comentario: Optional[str] = Field(default=None, max_length=500)
    etiquetas: List[str] = Field(default_factory=list, max_length=10)


class ResenaUpdate(_Base):
    calificacion: int = Field(default=None, ge=1, le=5)
    comentario: Optional[str] = Field(default=None, max_length=500)
    etiquetas: List[str] = Field(default=None, max_length=10)


class EventoCreate(_Base):
    titulo: str = Field(min_length=1, max_length=150)
    descripcion: Optional[str] = Field(default=None, max_length=500)
    fecha: date
    cupo: int = Field(ge=1)
    lugar: Optional[str] = Field(default=None, max_length=100)


class EventoUpdate(_Base):
    titulo: str = Field(default=None, min_length=1, max_length=150)
    descripcion: Optional[str] = Field(default=None, max_length=500)
    fecha: date = Field(default=None)
    cupo: int = Field(default=None, ge=1)
    lugar: Optional[str] = Field(default=None, max_length=100)


# ----------------------------------------------------------------------- Redis

EstadoReserva = Literal["pendiente", "cumplida", "cancelada"]


class ReservaCreate(_Base):
    id_libro: int = Field(ge=1)
    id_socio: int = Field(ge=1)
    estado: EstadoReserva = "pendiente"
    fecha_reserva: Optional[date] = None


class ReservaUpdate(_Base):
    estado: EstadoReserva = Field(default=None)
