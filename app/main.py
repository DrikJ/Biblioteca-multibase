"""Punto de entrada: ``uvicorn app.main:app --reload``.

- ``/``      Panel web en español para administrar los 7 recursos.
- ``/docs``  Documentación interactiva (Swagger) de la API.
"""
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

from app.deps import get_container
from app.errors import AppError
from app.routers import ROUTERS
from app.routers.recursos import ETIQUETAS

PANEL = Path(__file__).parent / "static" / "index.html"

app = FastAPI(
    title="Biblioteca Multibase · API",
    version="1.1.0",
    description=(
        "Web Service con tres motores de base de datos: **MySQL** (relacional: autores, libros, socios, préstamos), "
        "**MongoDB** (documentos: reseñas, eventos) y **Redis** (clave-valor: reservas).\n\n"
        "Todos los recursos ofrecen **GET, POST, PATCH y DELETE**. El borrado es **lógico**: el registro solo se marca "
        "como eliminado.\n\n"
        "👉 Para usar el sistema de forma visual abre el **panel** en [/](/)."
    ),
    openapi_tags=ETIQUETAS,
    swagger_ui_parameters={
        "defaultModelsExpandDepth": -1,  # oculta la sección "Schemas"
        "tryItOutEnabled": True,          # los formularios ya vienen editables
        "displayRequestDuration": True,
        "filter": True,
    },
)


@app.exception_handler(AppError)
async def manejar_error_de_aplicacion(request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/", include_in_schema=False, response_class=HTMLResponse)
def panel():
    return HTMLResponse(PANEL.read_text(encoding="utf-8"))


@app.get("/info", tags=["Panel y sistema"], summary="Información del servicio")
def info():
    return {
        "servicio": "Biblioteca Multibase",
        "panel": "/",
        "documentacion": "/docs",
        "recursos": {
            "mysql": ["autores", "libros", "socios", "prestamos"],
            "mongodb": ["resenas", "eventos"],
            "redis": ["reservas"],
        },
    }


@app.get("/health", tags=["Panel y sistema"], summary="Estado de las tres bases de datos")
def salud(c=Depends(get_container)):
    ok, detalle = c.salud()
    return JSONResponse(status_code=200 if ok else 503, content={"estado": "ok" if ok else "degradado", **detalle})


for router in ROUTERS:
    app.include_router(router)
