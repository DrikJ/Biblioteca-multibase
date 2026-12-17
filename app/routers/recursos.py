"""Los siete recursos del Web Service, repartidos en tres motores de base de datos."""
from app import schemas as s
from app.routers.factory import construir_router

ROUTERS = [
    # MySQL (relacional)
    construir_router("autores", "Autores (MySQL)", "autores", s.AutorCreate, s.AutorUpdate, singular="autor"),
    construir_router("libros", "Libros (MySQL)", "libros", s.LibroCreate, s.LibroUpdate, singular="libro"),
    construir_router("socios", "Socios (MySQL)", "socios", s.SocioCreate, s.SocioUpdate, singular="socio"),
    construir_router("prestamos", "Préstamos (MySQL)", "prestamos", s.PrestamoCreate, s.PrestamoUpdate, singular="préstamo"),
    # MongoDB (documentos)
    construir_router("resenas", "Reseñas (MongoDB)", "resenas", s.ResenaCreate, s.ResenaUpdate, tipo_id=str, singular="reseña"),
    construir_router("eventos", "Eventos (MongoDB)", "eventos", s.EventoCreate, s.EventoUpdate, tipo_id=str, singular="evento"),
    # Redis (clave-valor)
    construir_router("reservas", "Reservas (Redis)", "reservas", s.ReservaCreate, s.ReservaUpdate, singular="reserva"),
]

ETIQUETAS = [
    {"name": "Panel y sistema", "description": "Estado de las tres bases de datos."},
    {"name": "Autores (MySQL)", "description": "Escritores. No se elimina un autor con libros activos."},
    {"name": "Libros (MySQL)", "description": "Catálogo. `disponible` cambia solo al prestar o devolver."},
    {"name": "Socios (MySQL)", "description": "Personas registradas en la biblioteca."},
    {"name": "Préstamos (MySQL)", "description": "Un libro solo puede tener un préstamo activo."},
    {"name": "Reseñas (MongoDB)", "description": "Documentos con calificación, comentario y etiquetas."},
    {"name": "Eventos (MongoDB)", "description": "Actividades de la biblioteca."},
    {"name": "Reservas (Redis)", "description": "Claves `reserva:<id>` en Redis."},
]
