"""Configuración leída de variables de entorno (o de un archivo .env)."""
import os
from dataclasses import dataclass

try:  # python-dotenv es opcional
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


@dataclass
class Settings:
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3307
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "biblioteca_multibase"
    mongo_uri: str = "mongodb://127.0.0.1:27017"
    mongo_db: str = "biblioteca_multibase"
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_db: int = 0


def get_settings() -> Settings:
    env = os.environ.get
    return Settings(
        mysql_host=env("MYSQL_HOST", "127.0.0.1"),
        mysql_port=int(env("MYSQL_PORT", "3307")),
        mysql_user=env("MYSQL_USER", "root"),
        mysql_password=env("MYSQL_PASSWORD", ""),
        mysql_database=env("MYSQL_DATABASE", "biblioteca_multibase"),
        mongo_uri=env("MONGO_URI", "mongodb://127.0.0.1:27017"),
        mongo_db=env("MONGO_DB", "biblioteca_multibase"),
        redis_host=env("REDIS_HOST", "127.0.0.1"),
        redis_port=int(env("REDIS_PORT", "6379")),
        redis_db=int(env("REDIS_DB", "0")),
    )
