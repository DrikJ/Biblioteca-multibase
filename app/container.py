"""Contenedor de dependencias: crea los servicios con sus conexiones."""
from app.repositories import MongoRepo, parse_object_id, reservas_repo
from app.services import (
    AutorService,
    Catalogo,
    EventoService,
    LibroService,
    PrestamoService,
    ReservaService,
    ResenaService,
    SocioService,
)


class Container:
    def __init__(self, mysql, mongo_db, redis_client, parse_id=parse_object_id, pings=None):
        catalogo = Catalogo(mysql)
        # MySQL (relacional)
        self.autores = AutorService(mysql)
        self.libros = LibroService(mysql)
        self.socios = SocioService(mysql)
        self.prestamos = PrestamoService(mysql)
        # MongoDB (documentos)
        self.resenas = ResenaService(MongoRepo(mongo_db["resenas"], parse_id), catalogo)
        self.eventos = EventoService(MongoRepo(mongo_db["eventos"], parse_id))
        # Redis (clave-valor)
        self.reservas = ReservaService(reservas_repo(redis_client), catalogo)
        self._pings = pings or {}

    def salud(self):
        """Devuelve (todo_ok, detalle_por_motor)."""
        detalle, ok = {}, True
        for motor, ping in self._pings.items():
            try:
                ping()
                detalle[motor] = "ok"
            except Exception as exc:  # noqa: BLE001
                ok = False
                detalle[motor] = f"error: {type(exc).__name__}"
        return ok, detalle


def crear_container(settings):
    """Abre las conexiones reales (importa los drivers solo aquí)."""
    from app.db.mongo import crear_base_mongo, ping_mongo
    from app.db.mysql import MySQLDatabase
    from app.db.redis_client import crear_cliente_redis

    mysql = MySQLDatabase(
        settings.mysql_host, settings.mysql_port, settings.mysql_user, settings.mysql_password, settings.mysql_database
    )
    mongo_db = crear_base_mongo(settings.mongo_uri, settings.mongo_db)
    cliente_redis = crear_cliente_redis(settings.redis_host, settings.redis_port, settings.redis_db)
    return Container(
        mysql,
        mongo_db,
        cliente_redis,
        pings={"mysql": mysql.ping, "mongodb": lambda: ping_mongo(mongo_db), "redis": cliente_redis.ping},
    )
