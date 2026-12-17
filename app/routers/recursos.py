"""Los siete recursos del Web Service, repartidos en tres motores de base de datos."""
from app import schemas as s
from app.routers.factory import construir_router

ROUTERS = [
    # MySQL (relacional)
    construir_router("autores", "Autores (MySQL)", "autores", s.AutorCreate, s.AutorUpdate),
    construir_router("libros", "Libros (MySQL)", "libros", s.LibroCreate, s.LibroUpdate),
    construir_router("socios", "Socios (MySQL)", "socios", s.SocioCreate, s.SocioUpdate),
    construir_router("prestamos", "Préstamos (MySQL)", "prestamos", s.PrestamoCreate, s.PrestamoUpdate),
    # MongoDB (documentos)
    construir_router("resenas", "Reseñas (MongoDB)", "resenas", s.ResenaCreate, s.ResenaUpdate, tipo_id=str),
    construir_router("eventos", "Eventos (MongoDB)", "eventos", s.EventoCreate, s.EventoUpdate, tipo_id=str),
    # Redis (clave-valor)
    construir_router("reservas", "Reservas (Redis)", "reservas", s.ReservaCreate, s.ReservaUpdate),
]
