import pytest

from app.errors import BadRequestError, ConflictError, InvalidReferenceError, NotFoundError


def autor(ctx, nombre="Autor"):
    return ctx.c.autores.crear({"nombre": nombre})


def libro(ctx, id_autor, isbn="12345"):
    return ctx.c.libros.crear({"titulo": "L", "id_autor": id_autor, "isbn": isbn})


def socio(ctx, correo="a@b.co"):
    return ctx.c.socios.crear({"nombre": "S", "correo": correo})


def test_borrado_logico_no_elimina_la_fila(ctx):
    a = autor(ctx)
    ctx.c.autores.eliminar(a["id_autor"])
    assert ctx.sql.contar_filas("autores") == 1  # la fila sigue existiendo
    with pytest.raises(NotFoundError):
        ctx.c.autores.obtener(a["id_autor"])
    assert ctx.c.autores.listar() == []
    ev = ctx.c.autores.obtener(a["id_autor"], incluir_eliminados=True)
    assert ev["eliminado"] is True and ev["eliminado_en"]


def test_no_se_puede_eliminar_dos_veces_ni_actualizar_eliminado(ctx):
    a = autor(ctx)
    ctx.c.autores.eliminar(a["id_autor"])
    with pytest.raises(NotFoundError):
        ctx.c.autores.eliminar(a["id_autor"])
    with pytest.raises(NotFoundError):
        ctx.c.autores.actualizar(a["id_autor"], {"nombre": "Z"})


def test_patch_vacio_es_400(ctx):
    a = autor(ctx)
    with pytest.raises(BadRequestError):
        ctx.c.autores.actualizar(a["id_autor"], {})


def test_patch_parcial(ctx):
    a = autor(ctx)
    r = ctx.c.autores.actualizar(a["id_autor"], {"nacionalidad": "MX"})
    assert r["nacionalidad"] == "MX" and r["nombre"] == "Autor"


def test_libro_requiere_autor_valido(ctx):
    with pytest.raises(InvalidReferenceError):
        libro(ctx, 999)


def test_autor_con_libros_no_se_elimina(ctx):
    a = autor(ctx)
    libro(ctx, a["id_autor"])
    with pytest.raises(ConflictError):
        ctx.c.autores.eliminar(a["id_autor"])


def test_isbn_duplicado_409(ctx):
    a = autor(ctx)
    libro(ctx, a["id_autor"], "11111")
    with pytest.raises(ConflictError):
        libro(ctx, a["id_autor"], "11111")


def test_correo_duplicado_409(ctx):
    socio(ctx, "x@y.co")
    with pytest.raises(ConflictError):
        socio(ctx, "x@y.co")


def test_flujo_de_prestamo(ctx):
    a = autor(ctx)
    l = libro(ctx, a["id_autor"])
    s = socio(ctx)
    p = ctx.c.prestamos.crear({"id_libro": l["id_libro"], "id_socio": s["id_socio"]})
    assert ctx.c.libros.obtener(l["id_libro"])["disponible"] is False
    with pytest.raises(ConflictError):  # libro ya prestado
        ctx.c.prestamos.crear({"id_libro": l["id_libro"], "id_socio": s["id_socio"]})
    with pytest.raises(ConflictError):  # libro con préstamo activo
        ctx.c.libros.eliminar(l["id_libro"])
    with pytest.raises(ConflictError):  # socio con préstamo activo
        ctx.c.socios.eliminar(s["id_socio"])
    ctx.c.prestamos.actualizar(p["id_prestamo"], {"fecha_devolucion": "2999-01-01"})
    assert ctx.c.libros.obtener(l["id_libro"])["disponible"] is True
    ctx.c.libros.eliminar(l["id_libro"])
    ctx.c.socios.eliminar(s["id_socio"])


def test_devolucion_anterior_al_prestamo(ctx):
    a = autor(ctx)
    l = libro(ctx, a["id_autor"])
    s = socio(ctx)
    p = ctx.c.prestamos.crear({"id_libro": l["id_libro"], "id_socio": s["id_socio"], "fecha_prestamo": "2026-05-10"})
    with pytest.raises(BadRequestError):
        ctx.c.prestamos.actualizar(p["id_prestamo"], {"fecha_devolucion": "2026-05-01"})


def test_eliminar_prestamo_activo_libera_libro(ctx):
    a = autor(ctx)
    l = libro(ctx, a["id_autor"])
    s = socio(ctx)
    p = ctx.c.prestamos.crear({"id_libro": l["id_libro"], "id_socio": s["id_socio"]})
    ctx.c.prestamos.eliminar(p["id_prestamo"])
    assert ctx.c.libros.obtener(l["id_libro"])["disponible"] is True
    assert ctx.sql.contar_filas("prestamos") == 1


def test_prestamo_con_referencias_invalidas(ctx):
    with pytest.raises(InvalidReferenceError):
        ctx.c.prestamos.crear({"id_libro": 1, "id_socio": 1})
