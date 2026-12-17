"""Acceso a MongoDB (base de datos de documentos) con PyMongo."""
from pymongo import MongoClient


def crear_base_mongo(uri: str, nombre_db: str):
    cliente = MongoClient(uri, serverSelectionTimeoutMS=3000)
    return cliente[nombre_db]


def ping_mongo(base) -> None:
    base.client.admin.command("ping")
