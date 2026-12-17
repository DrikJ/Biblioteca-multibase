"""Lógica de negocio: reglas, validaciones entre bases y borrado lógico."""
from datetime import date, datetime

from app.errors import BadRequestError, ConflictError, InvalidReferenceError, NotFoundError
from app.repositories import autores_repo, libros_repo, prestamos_repo, socios_repo


def ahora() -> str:
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def hoy() -> str:
    return date.today().isoformat()


# ================================================================== MySQL (relacional)


class SQLService:
    """CRUD con borrado lógico para recursos guardados en MySQL.

    Cada método corre en UNA transacción; las subclases añaden reglas con los ganchos
    ``_validar_crear``, ``_validar_actualizar`` y ``_antes_de_eliminar``.
    """

    nombre = "Registro"
    make_repo = None  # función ex -> SQLRepo

    def __init__(self, db):
        self.db = db

    def _repo(self, ex):
        return type(self).make_repo(ex)

    # ganchos -----------------------------------------------------------------
    def _validar_crear(self, ex, data):
        pass

    def _validar_actualizar(self, ex, actual, data):
        pass

    def _despues_de_actualizar(self, ex, antes, despues):
        pass

    def _antes_de_eliminar(self, ex, registro):
        pass

    # operaciones -------------------------------------------------------------
    def listar(self, limit=50, offset=0, incluir_eliminados=False):
        with self.db.transaction() as ex:
            return self._repo(ex).list(limit, offset, incluir_eliminados)

    def obtener(self, id_, incluir_eliminados=False):
        with self.db.transaction() as ex:
            rec = self._repo(ex).get(id_, incluir_eliminados)
            if rec is None:
                raise NotFoundError(f"{self.nombre} {id_} no encontrado")
            return rec

    def crear(self, data):
        with self.db.transaction() as ex:
            data = dict(data)
            self._validar_crear(ex, data)
            return self._repo(ex).create(data)

    def actualizar(self, id_, data):
        if not data:
            raise BadRequestError("El cuerpo no contiene campos para actualizar")
        with self.db.transaction() as ex:
            repo = self._repo(ex)
            actual = repo.get(id_)
            if actual is None:
                raise NotFoundError(f"{self.nombre} {id_} no encontrado")
            self._validar_actualizar(ex, actual, data)
            nuevo = repo.update(id_, data)
            self._despues_de_actualizar(ex, actual, nuevo)
            return nuevo

    def eliminar(self, id_):
        """Borrado LÓGICO: marca eliminado = 1, no borra la fila."""
        with self.db.transaction() as ex:
            repo = self._repo(ex)
            rec = repo.get(id_)
            if rec is None:
                raise NotFoundError(f"{self.nombre} {id_} no encontrado")
            self._antes_de_eliminar(ex, rec)
            repo.soft_delete(id_, ahora())
            return repo.get(id_, incluir_eliminados=True)


class AutorService(SQLService):
    nombre = "Autor"
    make_repo = staticmethod(autores_repo)

    def _antes_de_eliminar(self, ex, registro):
        if libros_repo(ex).count_where("id_autor = %s", [registro["id_autor"]]):
            raise ConflictError("No se puede eliminar un autor que tiene libros activos")


class LibroService(SQLService):
    nombre = "Libro"
    make_repo = staticmethod(libros_repo)

    def _validar_crear(self, ex, data):
        if autores_repo(ex).get(data["id_autor"]) is None:
            raise InvalidReferenceError(f"id_autor {data['id_autor']} no existe")

    def _validar_actualizar(self, ex, actual, data):
        if "id_autor" in data and autores_repo(ex).get(data["id_autor"]) is None:
            raise InvalidReferenceError(f"id_autor {data['id_autor']} no existe")

    def _antes_de_eliminar(self, ex, registro):
        if prestamos_repo(ex).count_where("id_libro = %s AND fecha_devolucion IS NULL", [registro["id_libro"]]):
            raise ConflictError("No se puede eliminar un libro con un préstamo activo")


class SocioService(SQLService):
    nombre = "Socio"
    make_repo = staticmethod(socios_repo)

    def _validar_crear(self, ex, data):
        data.setdefault("fecha_alta", hoy())

    def _antes_de_eliminar(self, ex, registro):
        if prestamos_repo(ex).count_where("id_socio = %s AND fecha_devolucion IS NULL", [registro["id_socio"]]):
            raise ConflictError("No se puede eliminar un socio con préstamos activos")


class PrestamoService(SQLService):
    nombre = "Préstamo"
    make_repo = staticmethod(prestamos_repo)

    def _validar_crear(self, ex, data):
        libro = libros_repo(ex).get(data["id_libro"])
        if libro is None:
            raise InvalidReferenceError(f"id_libro {data['id_libro']} no existe")
        if socios_repo(ex).get(data["id_socio"]) is None:
            raise InvalidReferenceError(f"id_socio {data['id_socio']} no existe")
        if not libro["disponible"]:
            raise ConflictError("El libro no está disponible: ya tiene un préstamo activo")
        data.setdefault("fecha_prestamo", hoy())
        # el libro queda marcado como no disponible dentro de la misma transacción
        libros_repo(ex).update(libro["id_libro"], {"disponible": 0})

    def _validar_actualizar(self, ex, actual, data):
        prestamo = data.get("fecha_prestamo", actual["fecha_prestamo"])
        devolucion = data.get("fecha_devolucion", actual["fecha_devolucion"])
        if devolucion is not None and str(devolucion) < str(prestamo):
            raise BadRequestError("fecha_devolucion no puede ser anterior a fecha_prestamo")
        if "fecha_devolucion" in data and data["fecha_devolucion"] is None and actual["fecha_devolucion"] is not None:
            # reabrir un préstamo: el libro debe estar libre
            libro = libros_repo(ex).get(actual["id_libro"])
            if libro is not None and not libro["disponible"]:
                raise ConflictError("No se puede reabrir: el libro ya está prestado")

    def _despues_de_actualizar(self, ex, antes, despues):
        if antes["fecha_devolucion"] is None and despues["fecha_devolucion"] is not None:
            libros_repo(ex).update(despues["id_libro"], {"disponible": 1})
        elif antes["fecha_devolucion"] is not None and despues["fecha_devolucion"] is None:
            libros_repo(ex).update(despues["id_libro"], {"disponible": 0})

    def _antes_de_eliminar(self, ex, registro):
        if registro["fecha_devolucion"] is None:  # préstamo activo: libera el libro
            libros_repo(ex).update(registro["id_libro"], {"disponible": 1})


# ================================================= MongoDB y Redis (misma interfaz de repo)


class Catalogo:
    """Valida contra MySQL que un libro o socio exista (integración entre bases)."""

    def __init__(self, mysql_db):
        self.db = mysql_db

    def exige_libro(self, id_libro):
        with self.db.transaction() as ex:
            if libros_repo(ex).get(id_libro) is None:
                raise InvalidReferenceError(f"id_libro {id_libro} no existe en MySQL")

    def exige_socio(self, id_socio):
        with self.db.transaction() as ex:
            if socios_repo(ex).get(id_socio) is None:
                raise InvalidReferenceError(f"id_socio {id_socio} no existe en MySQL")


class RepoService:
    """CRUD con borrado lógico para recursos de MongoDB o Redis."""

    nombre = "Registro"

    def __init__(self, repo, catalogo=None):
        self.repo, self.catalogo = repo, catalogo

    def _preparar_crear(self, data):
        return data

    def _validar_actualizar(self, data):
        pass

    def listar(self, limit=50, offset=0, incluir_eliminados=False):
        return self.repo.list(limit, offset, incluir_eliminados)

    def obtener(self, id_, incluir_eliminados=False):
        rec = self.repo.get(id_, incluir_eliminados)
        if rec is None:
            raise NotFoundError(f"{self.nombre} {id_} no encontrado")
        return rec

    def crear(self, data):
        return self.repo.create(self._preparar_crear(dict(data)))

    def actualizar(self, id_, data):
        if not data:
            raise BadRequestError("El cuerpo no contiene campos para actualizar")
        self._validar_actualizar(data)
        rec = self.repo.update(id_, data)
        if rec is None:
            raise NotFoundError(f"{self.nombre} {id_} no encontrado")
        return rec

    def eliminar(self, id_):
        """Borrado LÓGICO: marca eliminado = true, no borra el registro."""
        if not self.repo.soft_delete(id_, ahora()):
            raise NotFoundError(f"{self.nombre} {id_} no encontrado")
        return self.repo.get(id_, incluir_eliminados=True)


class ResenaService(RepoService):
    nombre = "Reseña"

    def _preparar_crear(self, data):
        self.catalogo.exige_libro(data["id_libro"])
        self.catalogo.exige_socio(data["id_socio"])
        data.setdefault("creado_en", ahora())
        return data


class EventoService(RepoService):
    nombre = "Evento"


class ReservaService(RepoService):
    nombre = "Reserva"

    def _preparar_crear(self, data):
        self.catalogo.exige_libro(data["id_libro"])
        self.catalogo.exige_socio(data["id_socio"])
        data.setdefault("estado", "pendiente")
        data.setdefault("fecha_reserva", hoy())
        return data
