"""Fábrica de routers: genera GET (lista y detalle), POST, PATCH y DELETE (lógico) de un recurso."""
from fastapi import APIRouter, Depends, Query

from app.deps import get_container


def construir_router(prefijo, etiqueta, servicio, Crear, Actualizar, tipo_id=int):
    router = APIRouter(prefix=f"/{prefijo}", tags=[etiqueta])

    def svc(c):
        return getattr(c, servicio)

    @router.get("", summary=f"Listar {prefijo}")
    def listar(
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
        incluir_eliminados: bool = Query(False, description="Incluir los registros marcados como eliminados"),
        c=Depends(get_container),
    ):
        return svc(c).listar(limit, offset, incluir_eliminados)

    @router.get("/{item_id}", summary=f"Obtener un registro de {prefijo}")
    def obtener(
        item_id: tipo_id,
        incluir_eliminados: bool = Query(False),
        c=Depends(get_container),
    ):
        return svc(c).obtener(item_id, incluir_eliminados)

    @router.post("", status_code=201, summary=f"Crear en {prefijo}")
    def crear(datos: Crear, c=Depends(get_container)):
        return svc(c).crear(datos.model_dump(mode="json", exclude_none=True))

    @router.patch("/{item_id}", summary=f"Actualizar parcialmente en {prefijo}")
    def actualizar(item_id: tipo_id, datos: Actualizar, c=Depends(get_container)):
        return svc(c).actualizar(item_id, datos.model_dump(mode="json", exclude_unset=True))

    @router.delete("/{item_id}", summary=f"Eliminar (lógico) en {prefijo}")
    def eliminar(item_id: tipo_id, c=Depends(get_container)):
        return svc(c).eliminar(item_id)

    return router
