"""Acceso a MySQL (motor relacional) con PyMySQL.

Cada operación abre una conexión corta dentro de ``transaction()``: si el bloque
termina bien se confirma (COMMIT) y si lanza una excepción se revierte (ROLLBACK).
"""
from contextlib import contextmanager

import pymysql

from app.errors import ConflictError


class Executor:
    """Envuelve un cursor y traduce errores de integridad a ConflictError."""

    def __init__(self, cursor):
        self._cur = cursor

    def _run(self, sql, params):
        try:
            self._cur.execute(sql, tuple(params))
        except pymysql.err.IntegrityError as exc:
            raise ConflictError(f"Violación de integridad en la base de datos: {exc.args[-1]}") from exc

    def query(self, sql, params=()):
        self._run(sql, params)
        return list(self._cur.fetchall())

    def execute(self, sql, params=()):
        """Devuelve (filas_afectadas, ultimo_id_insertado)."""
        self._run(sql, params)
        return self._cur.rowcount, self._cur.lastrowid


class MySQLDatabase:
    def __init__(self, host, port, user, password, database):
        self._cfg = dict(host=host, port=port, user=user, password=password, database=database)

    @contextmanager
    def transaction(self):
        conn = pymysql.connect(
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
            connect_timeout=5,
            **self._cfg,
        )
        try:
            with conn.cursor() as cur:
                yield Executor(cur)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def ping(self):
        with self.transaction() as ex:
            ex.query("SELECT 1 AS ok")
