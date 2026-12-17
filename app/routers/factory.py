"""Fábrica de routers: genera GET (lista y detalle), POST, PATCH y DELETE (lógico) de un recurso."""
from fastapi import APIRouter, Depends, Path, Query

from app.deps import get_container

ERRORES = {
    400: {"description": "Petición incorrecta (por ejemplo, PATCH sin campos)"},
    404: {"description": "No existe o está eliminado"},
    409: {"description": "Conflicto con una regla de negocio o dato repetido"},
    422: {"description": "Datos inválidos o referencia a un registro inexistente"},
}


def _errores(*codigos):
    return {c: ERRORES[c] for c in codigos}


def construir_router(prefijo, etiqueta, servicio, Crear, Actualizar, tipo_id=int, singular="registro"):
    router = APIRouter(prefix=f"/{prefijo}", tags=[etiqueta])
    desc_id = "ID del registro (texto de MongoDB)" if tipo_id is str else "ID del registro"

    def svc(c):
        return getattr(c, servicio)

    @router.get(
        "",
        summary=f"Listar {prefijo}",
        description=f"Devuelve los registros de **{prefijo}**. Por defecto oculta los eliminados.",
        response_description="Lista de registros",
    )
    def listar(
        limit: int = Query(50, ge=1, le=200, description="Máximo de registros a devolver"),
        offset: int = Query(0, ge=0, description="Cuántos registros saltar (paginación)"),
        incluir_eliminados: bool = Query(False, description="Incluir los registros marcados como eliminados"),
        c=Depends(get_container),
    ):
        return svc(c).listar(limit, offset, incluir_eliminados)

    @router.get(
        "/{item_id}",
        summary=f"Consultar un {singular}",
        response_description="El registro solicitado",
        responses=_errores(404),
    )
    def obtener(
        item_id: tipo_id = Path(description=desc_id),
        incluir_eliminados: bool = Query(False, description="Permite consultar un registro eliminado"),
        c=Depends(get_container),
    ):
        return svc(c).obtener(item_id, incluir_eliminados)

    @router.post(
        "",
        status_code=201,
        summary=f"Crear un {singular}",
        response_description="Registro creado",
        responses=_errores(409, 422),
    )
    def crear(datos: Crear, c=Depends(get_container)):
        return svc(c).crear(datos.model_dump(mode="json", exclude_none=True))

    @router.patch(
        "/{item_id}",
        summary=f"Modificar un {singular}",
        description="Actualización **parcial**: envía solo los campos que quieras cambiar.",
        response_description="Registro actualizado",
        responses=_errores(400, 404, 409, 422),
    )
    def actualizar(datos: Actualizar, item_id: tipo_id = Path(description=desc_id), c=Depends(get_container)):
        return svc(c).actualizar(item_id, datos.model_dump(mode="json", exclude_unset=True))

    @router.delete(
        "/{item_id}",
        summary=f"Eliminar un {singular} (borrado lógico)",
        description="No borra el registro: lo marca con `eliminado = true` y guarda la fecha en `eliminado_en`.",
        response_description="Registro marcado como eliminado",
        responses=_errores(404, 409),
    )
    def eliminar(item_id: tipo_id = Path(description=desc_id), c=Depends(get_container)):
        return svc(c).eliminar(item_id)

    return router
