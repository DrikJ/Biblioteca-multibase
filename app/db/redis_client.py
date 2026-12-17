"""Acceso a Redis (base de datos clave-valor)."""
import redis


def crear_cliente_redis(host: str, port: int, db: int):
    return redis.Redis(host=host, port=port, db=db, decode_responses=True, socket_connect_timeout=3)
