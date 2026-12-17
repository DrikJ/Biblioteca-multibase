"""Prueba de humo contra la API en ejecución (solo biblioteca estándar).

Uso:  python scripts/smoke_test.py [http://localhost:8000]
Crea un registro en cada uno de los 7 recursos y prueba GET, PATCH y DELETE lógico.
"""
import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
fallos = 0


def _cuerpo(raw):
    try:
        return json.loads(raw or b"null")
    except ValueError:  # la respuesta no es JSON (p. ej. "Internal Server Error")
        return {"_texto": raw.decode("utf-8", "replace")[:300]}


def llamar(metodo, ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(BASE + ruta, data=datos, method=metodo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, _cuerpo(r.read())
    except urllib.error.HTTPError as e:
        return e.code, _cuerpo(e.read())
    except (urllib.error.URLError, ConnectionError) as e:
        sys.exit(f"No se pudo conectar a {BASE}: {e}. ¿Está corriendo 'docker compose up'?")


def check(nombre, obtenido, esperado):
    global fallos
    ok = obtenido == esperado
    fallos += 0 if ok else 1
    print(("OK   " if ok else "FALLO"), nombre, "" if ok else f"(esperado {esperado}, obtenido {obtenido})")


st, salud = llamar("GET", "/health")
print(f"GET /health -> {st} {salud}")
if st != 200:
    sys.exit("La API no está sana; revisa la ventana de 'docker compose up' (líneas api-1) y corrige antes de seguir.")

_, a = llamar("POST", "/autores", {"nombre": "Autor de prueba"})
_, l = llamar("POST", "/libros", {"titulo": "Libro de prueba", "id_autor": a["id_autor"]})
_, s = llamar("POST", "/socios", {"nombre": "Socio de prueba"})
st, p = llamar("POST", "/prestamos", {"id_libro": l["id_libro"], "id_socio": s["id_socio"]})
check("POST /prestamos", st, 201)
_, r = llamar("POST", "/resenas", {"id_libro": l["id_libro"], "id_socio": s["id_socio"], "calificacion": 5})
_, e = llamar("POST", "/eventos", {"titulo": "Club de lectura", "fecha": "2026-12-31", "cupo": 20})
st, rv = llamar("POST", "/reservas", {"id_libro": l["id_libro"], "id_socio": s["id_socio"]})
check("POST /reservas", st, 201)

recursos = [
    ("autores", a["id_autor"], {"nacionalidad": "MX"}),
    ("libros", l["id_libro"], {"anio": 2026}),
    ("socios", s["id_socio"], {"telefono": "3120000000"}),
    ("prestamos", p["id_prestamo"], {"fecha_devolucion": "2999-01-01"}),
    ("resenas", r["id"], {"comentario": "Excelente"}),
    ("eventos", e["id"], {"cupo": 25}),
    ("reservas", rv["id"], {"estado": "cumplida"}),
]
for nombre, id_, cambio in recursos:
    check(f"GET /{nombre}/{id_}", llamar("GET", f"/{nombre}/{id_}")[0], 200)
    check(f"PATCH /{nombre}/{id_}", llamar("PATCH", f"/{nombre}/{id_}", cambio)[0], 200)

# Borrado lógico: orden que respeta las reglas de negocio
for nombre, id_ in [("prestamos", p["id_prestamo"]), ("reservas", rv["id"]), ("resenas", r["id"]),
                    ("libros", l["id_libro"]), ("socios", s["id_socio"]), ("autores", a["id_autor"]),
                    ("eventos", e["id"])]:
    check(f"DELETE /{nombre}/{id_}", llamar("DELETE", f"/{nombre}/{id_}")[0], 200)
    check(f"GET /{nombre}/{id_} tras borrar -> 404", llamar("GET", f"/{nombre}/{id_}")[0], 404)
    st, reg = llamar("GET", f"/{nombre}/{id_}?incluir_eliminados=true")
    check(f"registro sigue existiendo (incluir_eliminados) /{nombre}/{id_}", (st, reg.get("eliminado")), (200, True))

print("\nTodo correcto" if not fallos else f"\n{fallos} verificación(es) fallaron")
sys.exit(1 if fallos else 0)
