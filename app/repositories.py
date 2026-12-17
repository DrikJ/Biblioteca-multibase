"""Repositorios: una clase por motor de base de datos.

Los tres exponen la misma idea (list / get / create / update / soft_delete) y
aplican el BORRADO LÓGICO: un registro "eliminado" no se borra, solo se marca
con ``eliminado = true`` y la fecha ``eliminado_en``.
"""

# --------------------------------------------------------------------------- MySQL


class SQLRepo:
    """Repositorio genérico para una tabla MySQL con columna ``eliminado``."""

    def __init__(self, ex, table, pk, columns):
        self.ex, self.table, self.pk, self.columns = ex, table, pk, list(columns)

    @staticmethod
    def _norm(row):
        if row is None:
            return None
        row = dict(row)
        for col in ("eliminado", "disponible"):
            if col in row and row[col] is not None:
                row[col] = bool(row[col])
        return row

    def _filtros(self, incluir_eliminados, filtros):
        where, params = [], []
        if not incluir_eliminados:
            where.append("eliminado = 0")
        for col, val in (filtros or {}).items():
            if col not in self.columns:
                raise ValueError(f"Columna no permitida: {col}")
            where.append(f"{col} = %s")
            params.append(val)
        return (" WHERE " + " AND ".join(where)) if where else "", params

    def list(self, limit=50, offset=0, incluir_eliminados=False, filtros=None):
        where, params = self._filtros(incluir_eliminados, filtros)
        sql = f"SELECT * FROM {self.table}{where} ORDER BY {self.pk} LIMIT %s OFFSET %s"
        return [self._norm(r) for r in self.ex.query(sql, params + [limit, offset])]

    def get(self, id_, incluir_eliminados=False):
        sql = f"SELECT * FROM {self.table} WHERE {self.pk} = %s"
        if not incluir_eliminados:
            sql += " AND eliminado = 0"
        filas = self.ex.query(sql, [id_])
        return self._norm(filas[0]) if filas else None

    def create(self, data):
        datos = {k: v for k, v in data.items() if k in self.columns}
        cols = ", ".join(datos)
        marcas = ", ".join(["%s"] * len(datos))
        _, nuevo_id = self.ex.execute(f"INSERT INTO {self.table} ({cols}) VALUES ({marcas})", list(datos.values()))
        return self.get(nuevo_id, incluir_eliminados=True)

    def update(self, id_, data):
        datos = {k: v for k, v in data.items() if k in self.columns}
        if datos:
            asignaciones = ", ".join(f"{k} = %s" for k in datos)
            self.ex.execute(
                f"UPDATE {self.table} SET {asignaciones} WHERE {self.pk} = %s AND eliminado = 0",
                list(datos.values()) + [id_],
            )
        return self.get(id_)

    def soft_delete(self, id_, ahora):
        filas, _ = self.ex.execute(
            f"UPDATE {self.table} SET eliminado = 1, eliminado_en = %s WHERE {self.pk} = %s AND eliminado = 0",
            [ahora, id_],
        )
        return filas > 0

    def count_where(self, condicion, params=()):
        """Cuenta registros NO eliminados que cumplen una condición SQL fija (definida en el código)."""
        filas = self.ex.query(
            f"SELECT COUNT(*) AS n FROM {self.table} WHERE eliminado = 0 AND {condicion}", list(params)
        )
        return int(filas[0]["n"])


def autores_repo(ex):
    return SQLRepo(ex, "autores", "id_autor", ["nombre", "nacionalidad", "fecha_nacimiento"])


def libros_repo(ex):
    return SQLRepo(ex, "libros", "id_libro", ["titulo", "isbn", "id_autor", "anio", "precio", "disponible"])


def socios_repo(ex):
    return SQLRepo(ex, "socios", "id_socio", ["nombre", "correo", "telefono", "fecha_alta"])


def prestamos_repo(ex):
    return SQLRepo(ex, "prestamos", "id_prestamo", ["id_libro", "id_socio", "fecha_prestamo", "fecha_devolucion"])


# ------------------------------------------------------------------------- MongoDB


def parse_object_id(valor):
    """Convierte un texto en ObjectId; devuelve None si no es un id válido."""
    from bson import ObjectId
    from bson.errors import InvalidId

    try:
        return ObjectId(valor)
    except (InvalidId, TypeError):
        return None


class MongoRepo:
    """Repositorio para una colección de MongoDB."""

    def __init__(self, coleccion, parse_id=parse_object_id):
        self.col = coleccion
        self.parse_id = parse_id

    @staticmethod
    def _salida(doc):
        resto = {k: v for k, v in doc.items() if k != "_id"}
        return {"id": str(doc["_id"]), **resto}

    @staticmethod
    def _filtro_base(incluir_eliminados):
        return {} if incluir_eliminados else {"eliminado": {"$ne": True}}

    def list(self, limit=50, offset=0, incluir_eliminados=False, filtros=None):
        filtro = {**self._filtro_base(incluir_eliminados), **(filtros or {})}
        cursor = self.col.find(filtro).sort("_id", 1).skip(offset).limit(limit)
        return [self._salida(d) for d in cursor]

    def get(self, id_, incluir_eliminados=False):
        oid = self.parse_id(id_)
        if oid is None:
            return None
        doc = self.col.find_one({"_id": oid, **self._filtro_base(incluir_eliminados)})
        return self._salida(doc) if doc else None

    def create(self, data):
        doc = {**data, "eliminado": False, "eliminado_en": None}
        res = self.col.insert_one(doc)
        return self.get(str(res.inserted_id), incluir_eliminados=True)

    def update(self, id_, data):
        oid = self.parse_id(id_)
        if oid is None:
            return None
        if data:
            res = self.col.update_one({"_id": oid, "eliminado": {"$ne": True}}, {"$set": data})
            if res.matched_count == 0:
                return None
        return self.get(id_)

    def soft_delete(self, id_, ahora):
        oid = self.parse_id(id_)
        if oid is None:
            return False
        res = self.col.update_one(
            {"_id": oid, "eliminado": {"$ne": True}}, {"$set": {"eliminado": True, "eliminado_en": ahora}}
        )
        return res.matched_count > 0


# --------------------------------------------------------------------------- Redis


class RedisRepo:
    """Repositorio clave-valor: cada registro es un hash ``<prefijo>:<id>``.

    - ``<prefijo>:seq``  contador para generar ids (INCR)
    - ``<prefijo>:ids``  conjunto con todos los ids (para listar)
    - ``<prefijo>:<id>`` hash con los campos del registro
    """

    def __init__(self, client, prefijo, campos, enteros=()):
        self.r, self.prefijo, self.campos, self.enteros = client, prefijo, list(campos), set(enteros)

    def _key(self, id_):
        return f"{self.prefijo}:{id_}"

    @staticmethod
    def _codificar(data):
        mapa = {}
        for k, v in data.items():
            if v is None:
                mapa[k] = ""
            elif isinstance(v, bool):
                mapa[k] = "1" if v else "0"
            else:
                mapa[k] = str(v)
        return mapa

    def _decodificar(self, id_, h):
        salida = {"id": int(id_)}
        for c in self.campos:
            v = h.get(c)
            if v in (None, ""):
                salida[c] = None
            elif c in self.enteros:
                salida[c] = int(v)
            else:
                salida[c] = v
        salida["eliminado"] = h.get("eliminado") == "1"
        salida["eliminado_en"] = h.get("eliminado_en") or None
        return salida

    def get(self, id_, incluir_eliminados=False):
        try:
            id_int = int(id_)
        except (TypeError, ValueError):
            return None
        if not self.r.exists(self._key(id_int)):
            return None
        rec = self._decodificar(id_int, self.r.hgetall(self._key(id_int)))
        if rec["eliminado"] and not incluir_eliminados:
            return None
        return rec

    def list(self, limit=50, offset=0, incluir_eliminados=False, filtros=None):
        ids = sorted(int(x) for x in self.r.smembers(f"{self.prefijo}:ids"))
        resultado = []
        for i in ids:
            rec = self.get(i, incluir_eliminados)
            if rec is None:
                continue
            if all(rec.get(k) == v for k, v in (filtros or {}).items()):
                resultado.append(rec)
        return resultado[offset : offset + limit]

    def create(self, data):
        nuevo_id = self.r.incr(f"{self.prefijo}:seq")
        mapa = {**self._codificar(data), "eliminado": "0", "eliminado_en": ""}
        self.r.hset(self._key(nuevo_id), mapping=mapa)
        self.r.sadd(f"{self.prefijo}:ids", nuevo_id)
        return self.get(nuevo_id, incluir_eliminados=True)

    def update(self, id_, data):
        if self.get(id_) is None:
            return None
        if data:
            self.r.hset(self._key(int(id_)), mapping=self._codificar(data))
        return self.get(id_)

    def soft_delete(self, id_, ahora):
        if self.get(id_) is None:
            return False
        self.r.hset(self._key(int(id_)), mapping={"eliminado": "1", "eliminado_en": ahora})
        return True


def reservas_repo(client):
    return RedisRepo(
        client,
        "reserva",
        campos=["id_libro", "id_socio", "estado", "fecha_reserva"],
        enteros=["id_libro", "id_socio"],
    )
