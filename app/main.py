"""Punto de entrada: ``uvicorn app.main:app --reload``."""
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse

from app.deps import get_container
from app.errors import AppError
from app.routers import ROUTERS

app = FastAPI(
    title="Biblioteca Multibase",
    version="1.0.0",
    description=(
        "Web Service con tres motores de base de datos: **MySQL** (relacional: autores, libros, socios, préstamos), "
        "**MongoDB** (documentos: reseñas, eventos) y **Redis** (clave-valor: reservas). "
        "Todos los recursos ofrecen GET, POST, PATCH y DELETE; el borrado es **lógico**."
    ),
)


@app.exception_handler(AppError)
async def manejar_error_de_aplicacion(request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/", tags=["Sistema"], summary="Información del servicio")
def raiz():
    return {
        "servicio": "Biblioteca Multibase",
        "documentacion": "/docs",
        "recursos": {
            "mysql": ["autores", "libros", "socios", "prestamos"],
            "mongodb": ["resenas", "eventos"],
            "redis": ["reservas"],
        },
    }


@app.get("/health", tags=["Sistema"], summary="Estado de las tres bases de datos")
def salud(c=Depends(get_container)):
    ok, detalle = c.salud()
    return JSONResponse(status_code=200 if ok else 503, content={"estado": "ok" if ok else "degradado", **detalle})


for router in ROUTERS:
    app.include_router(router)
