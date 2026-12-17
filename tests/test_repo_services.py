import pytest

from app.errors import BadRequestError, InvalidReferenceError, NotFoundError


def base(ctx):
    a = ctx.c.autores.crear({"nombre": "A"})
    l = ctx.c.libros.crear({"titulo": "L", "id_autor": a["id_autor"]})
    s = ctx.c.socios.crear({"nombre": "S"})
    return l["id_libro"], s["id_socio"]


# ---------------- MongoDB
def test_resena_valida_referencias_en_mysql(ctx):
    with pytest.raises(InvalidReferenceError):
        ctx.c.resenas.crear({"id_libro": 9, "id_socio": 9, "calificacion": 4})


def test_resena_crud_y_borrado_logico(ctx):
    il, is_ = base(ctx)
    r = ctx.c.resenas.crear({"id_libro": il, "id_socio": is_, "calificacion": 5, "etiquetas": ["x"]})
    assert r["id"] and r["eliminado"] is False
    r2 = ctx.c.resenas.actualizar(r["id"], {"calificacion": 3})
    assert r2["calificacion"] == 3 and r2["etiquetas"] == ["x"]
    ctx.c.resenas.eliminar(r["id"])
    assert len(ctx.mongo["resenas"].docs) == 1  # el documento sigue
    with pytest.raises(NotFoundError):
        ctx.c.resenas.obtener(r["id"])
    assert ctx.c.resenas.listar() == []
    assert ctx.c.resenas.obtener(r["id"], incluir_eliminados=True)["eliminado"] is True
    with pytest.raises(NotFoundError):
        ctx.c.resenas.eliminar(r["id"])


def test_evento_patch_vacio(ctx):
    e = ctx.c.eventos.crear({"titulo": "T", "fecha": "2026-12-20", "cupo": 10})
    with pytest.raises(BadRequestError):
        ctx.c.eventos.actualizar(e["id"], {})


def test_evento_id_inexistente(ctx):
    with pytest.raises(NotFoundError):
        ctx.c.eventos.obtener("nope")


# ---------------- Redis
def test_reserva_crud_y_borrado_logico(ctx):
    il, is_ = base(ctx)
    r = ctx.c.reservas.crear({"id_libro": il, "id_socio": is_})
    assert r["id"] == 1 and r["estado"] == "pendiente" and r["id_libro"] == il
    r2 = ctx.c.reservas.actualizar(r["id"], {"estado": "cumplida"})
    assert r2["estado"] == "cumplida"
    ctx.c.reservas.eliminar(r["id"])
    assert ctx.redis.exists("reserva:1") == 1  # la clave sigue en Redis
    with pytest.raises(NotFoundError):
        ctx.c.reservas.obtener(r["id"])
    assert ctx.c.reservas.listar() == []
    assert len(ctx.c.reservas.listar(incluir_eliminados=True)) == 1


def test_reserva_ids_incrementales_y_paginacion(ctx):
    il, is_ = base(ctx)
    for _ in range(3):
        ctx.c.reservas.crear({"id_libro": il, "id_socio": is_})
    assert [r["id"] for r in ctx.c.reservas.listar(limit=2, offset=1)] == [2, 3]


def test_reserva_referencia_invalida(ctx):
    with pytest.raises(InvalidReferenceError):
        ctx.c.reservas.crear({"id_libro": 1, "id_socio": 1})


def test_salud(ctx):
    ok, det = ctx.c.salud()
    assert ok and det["redis"] == "ok"
