"""Dependencia de FastAPI: un único contenedor para toda la aplicación."""
from app.config import get_settings
from app.container import crear_container

_container = None


def get_container():
    global _container
    if _container is None:
        _container = crear_container(get_settings())
    return _container
