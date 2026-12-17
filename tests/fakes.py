"""Dobles de prueba: SQLite en memoria (hace de MySQL), colección Mongo y Redis falsos.

Permiten probar toda la lógica de los servicios sin instalar los tres motores.
"""
import copy
import sqlite3
import uuid
from contextlib import contextmanager
from types import SimpleNamespace

from app.container import Container
from app.errors import ConflictError

ESQUEMA_SQLITE = """
PRAGMA foreign_keys = ON;
CREATE TABLE autores (id_autor INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL, nacionalidad TEXT,
  fecha_nacimiento TEXT, eliminado INTEGER NOT NULL DEFAULT 0, eliminado_en TEXT);
CREATE TABLE libros (id_libro INTEGER PRIMARY KEY AUTOINCREMENT, titulo TEXT NOT NULL, isbn TEXT UNIQUE,
  id_autor INTEGER NOT NULL REFERENCES autores(id_autor), anio INTEGER, precio REAL,
  disponible INTEGER NOT NULL DEFAULT 1, eliminado INTEGER NOT NULL DEFAULT 0, eliminado_en TEXT);
CREATE TABLE socios (id_socio INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL, correo TEXT UNIQUE,
  telefono TEXT, fecha_alta TEXT NOT NULL, eliminado INTEGER NOT NULL DEFAULT 0, eliminado_en TEXT);
CREATE TABLE prestamos (id_prestamo INTEGER PRIMARY KEY AUTOINCREMENT, id_libro INTEGER NOT NULL REFERENCES libros(id_libro),
  id_socio INTEGER NOT NULL REFERENCES socios(id_socio), fecha_prestamo TEXT NOT NULL, fecha_devolucion TEXT,
  eliminado INTEGER NOT NULL DEFAULT 0, eliminado_en TEXT);
"""


class _SQLiteExecutor:
    def __init__(self, cur):
        self.cur = cur

    def _run(self, sql, params):
        try:
            self.cur.execute(sql.replace("%s", "?"), tuple(params))
        except sqlite3.IntegrityError as exc:
            raise ConflictError(f"Violación de integridad: {exc}") from exc

    def query(self, sql, params=()):
        self._run(sql, params)
        return [dict(r) for r in self.cur.fetchall()]

    def execute(self, sql, params=()):
        self._run(sql, params)
        return self.cur.rowcount, self.cur.lastrowid


class SQLiteDatabase:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(ESQUEMA_SQLITE)

    @contextmanager
    def transaction(self):
        cur = self.conn.cursor()
        try:
            yield _SQLiteExecutor(cur)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def contar_filas(self, tabla):
        """Cuenta TODAS las filas (incluidas las eliminadas lógicamente)."""
        return self.conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]

    def ping(self):
        self.conn.execute("SELECT 1")


def _coincide(doc, filtro):
    for k, v in filtro.items():
        if isinstance(v, dict) and "$ne" in v:
            if doc.get(k) == v["$ne"]:
                return False
        elif doc.get(k) != v:
            return False
    return True


class FakeCursor:
    def __init__(self, docs):
        self.docs = docs

    def sort(self, *_):
        return self

    def skip(self, n):
        self.docs = self.docs[n:]
        return self

    def limit(self, n):
        self.docs = self.docs[:n]
        return self

    def __iter__(self):
        return iter(copy.deepcopy(self.docs))


class FakeCollection:
    def __init__(self):
        self.docs = []

    def insert_one(self, doc):
        doc["_id"] = uuid.uuid4().hex
        self.docs.append(copy.deepcopy(doc))
        return SimpleNamespace(inserted_id=doc["_id"])

    def find(self, filtro=None):
        return FakeCursor([d for d in self.docs if _coincide(d, filtro or {})])

    def find_one(self, filtro):
        for d in self.docs:
            if _coincide(d, filtro):
                return copy.deepcopy(d)
        return None

    def update_one(self, filtro, cambios):
        for d in self.docs:
            if _coincide(d, filtro):
                d.update(cambios["$set"])
                return SimpleNamespace(matched_count=1)
        return SimpleNamespace(matched_count=0)


class FakeMongoDB:
    def __init__(self):
        self.cols = {}

    def __getitem__(self, nombre):
        return self.cols.setdefault(nombre, FakeCollection())


class FakeRedis:
    def __init__(self):
        self.hashes, self.sets, self.counters = {}, {}, {}

    def incr(self, key):
        self.counters[key] = self.counters.get(key, 0) + 1
        return self.counters[key]

    def hset(self, key, mapping=None):
        assert mapping, "redis-py rechaza hset con mapping vacío"
        self.hashes.setdefault(key, {}).update({k: str(v) for k, v in mapping.items()})

    def hgetall(self, key):
        return dict(self.hashes.get(key, {}))

    def exists(self, key):
        return 1 if key in self.hashes else 0

    def sadd(self, key, *valores):
        self.sets.setdefault(key, set()).update(str(v) for v in valores)

    def smembers(self, key):
        return set(self.sets.get(key, set()))

    def ping(self):
        return True


def crear_container_de_prueba():
    sql, mongo, redis = SQLiteDatabase(), FakeMongoDB(), FakeRedis()
    c = Container(sql, mongo, redis, parse_id=lambda x: x, pings={"mysql": sql.ping, "mongodb": lambda: None, "redis": redis.ping})
    return c, sql, mongo, redis
