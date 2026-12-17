# Biblioteca Multibase

Web Service (FastAPI) que trabaja con **tres motores de base de datos** a la vez:

| Motor | Tipo | Recursos |
|---|---|---|
| MySQL 8 | Relacional | `autores`, `libros`, `socios`, `prestamos` |
| MongoDB 7 | NoSQL (documentos) | `resenas`, `eventos` |
| Redis 7 | Clave-valor | `reservas` |

Siete recursos en total. Todos ofrecen **GET, POST, PATCH y DELETE** y el borrado es **lógico**: el registro no se elimina, solo se marca (`eliminado = true` y `eliminado_en` con la fecha).

Integración entre bases: al crear una reseña (MongoDB) o una reserva (Redis) se valida en MySQL que el `id_libro` y el `id_socio` existan.

Incluye un **panel web en español** (http://localhost:8000) para consultar, crear, editar y eliminar registros sin escribir JSON, además de la documentación técnica de la API en `/docs`.

---

## Requisitos

- **Opción A (recomendada):** Docker Desktop (incluye Docker Compose).
- **Opción B (sin Docker para la API):** Python 3.11+ y MySQL 8, MongoDB y Redis instalados/corriendo.

## Instalación y ejecución

### Opción A — Docker Compose (todo en un comando)

```bash
git clone <URL-DEL-REPOSITORIO>
cd biblioteca-multibase
docker compose up --build
```

Esto levanta MySQL (con `db/mysql/init.sql` ya cargado), MongoDB, Redis y la API.

- **Panel web:** http://localhost:8000 — Documentación de la API (Swagger): http://localhost:8000/docs
- MySQL queda publicado en el puerto **3308** del equipo y MongoDB en el **27018** (para no chocar con instalaciones locales). Usuario de MySQL `root`, contraseña `biblioteca123` (se cambia con la variable `MYSQL_PASSWORD`).
- Para detener: `Ctrl+C` y `docker compose down` (agrega `-v` para borrar los datos).

### Opción B — Instalación local

1. Crear el entorno e instalar dependencias:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate      Linux/Mac: source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Crear el esquema de MySQL:
   ```bash
   mysql -u root -p -h 127.0.0.1 -P 3306 --default-character-set=utf8mb4 < db/mysql/init.sql
   ```
   (ajusta el puerto al de tu MySQL; MongoDB crea su base solo al insertar).
3. Copiar `.env.example` a `.env` y ajustar usuario, contraseña y puertos.
4. Iniciar MongoDB y Redis (servicios locales) y ejecutar la API:
   ```bash
   uvicorn app.main:app --reload
   ```

### Variables de entorno

| Variable | Por defecto | Descripción |
|---|---|---|
| `MYSQL_HOST` / `MYSQL_PORT` | `127.0.0.1` / `3307` | Servidor MySQL |
| `MYSQL_USER` / `MYSQL_PASSWORD` | `root` / — | Credenciales |
| `MYSQL_DATABASE` | `biblioteca_multibase` | Base de datos |
| `MONGO_URI` / `MONGO_DB` | `mongodb://127.0.0.1:27017` / `biblioteca_multibase` | MongoDB |
| `REDIS_HOST` / `REDIS_PORT` / `REDIS_DB` | `127.0.0.1` / `6379` / `0` | Redis |

## Probar el servicio

1. **Panel web:** abrir http://localhost:8000. Menú por motor de base de datos, formularios con listas desplegables, búsqueda, botón *Registrar devolución* en préstamos y casilla *Mostrar eliminados* para ver el borrado lógico.
   **Swagger:** http://localhost:8000/docs (cada operación ya trae un ejemplo de datos; presiona *Execute*).
2. **Estado de las bases:** `GET /health` (503 si alguna base no responde).
3. **Prueba de humo** (con la API corriendo): `python scripts/smoke_test.py`
4. **Pruebas automáticas:** `pytest` (la lógica se prueba con bases simuladas; las pruebas HTTP requieren `pip install -r requirements.txt`).

## Endpoints

Para cada recurso `{r}` ∈ `autores, libros, socios, prestamos, resenas, eventos, reservas`:

| Método | Ruta | Acción |
|---|---|---|
| GET | `/{r}` | Lista (`?limit=50&offset=0&incluir_eliminados=false`) |
| GET | `/{r}/{id}` | Detalle |
| POST | `/{r}` | Crear (201) |
| PATCH | `/{r}/{id}` | Actualización parcial |
| DELETE | `/{r}/{id}` | Borrado **lógico** |

Los ids de `resenas` y `eventos` son texto (ObjectId de MongoDB); los demás son enteros.

Ejemplo:
```bash
curl -X POST localhost:8000/autores -H "Content-Type: application/json" -d '{"nombre":"Julio Cortázar"}'
curl -X DELETE localhost:8000/autores/3          # lo marca como eliminado
curl localhost:8000/autores/3                    # 404
curl "localhost:8000/autores/3?incluir_eliminados=true"   # sigue existiendo, eliminado=true
```

### Reglas de negocio y códigos

- 400 PATCH sin campos · 404 id inexistente o eliminado · 409 conflicto · 422 datos o referencias inválidas.
- Un libro necesita un autor válido; no se elimina un autor con libros activos.
- Un préstamo requiere libro disponible (409 si ya está prestado) y lo marca no disponible; al registrar `fecha_devolucion` el libro vuelve a estar disponible.
- No se elimina un libro ni un socio con préstamo activo. `isbn` y `correo` son únicos.

## Estructura

```
app/
  main.py            # FastAPI, panel (/), /health, manejador de errores
  static/index.html  # panel web en español (HTML + JavaScript)
  routers/           # fábrica de rutas + los 7 recursos
  schemas.py         # validación (Pydantic)
  services.py        # reglas de negocio y borrado lógico
  repositories.py    # acceso a MySQL, MongoDB y Redis
  db/                # conexiones
db/mysql/init.sql    # esquema y datos de ejemplo
tests/               # pruebas
scripts/smoke_test.py
docker-compose.yml  Dockerfile  requirements.txt
docs/GUIA_GIT.md     # flujo de trabajo del equipo
```

## Trabajo en equipo (Git)

Ver `docs/GUIA_GIT.md`: ramas por integrante, commits y Pull Requests para que el historial muestre las aportaciones de todos.

## Solución de problemas

- *Puerto 3308/8000/27018/6379 ocupado:* cambia el puerto publicado en `docker-compose.yml`.
- *La API no arranca la primera vez:* MySQL tarda en inicializar; Compose espera su healthcheck, solo reintenta con `docker compose up`.
- *Cambié `init.sql` y no se refleja:* `docker compose down -v` y vuelve a levantar.
- *Error `cryptography` al conectar a MySQL 8:* `pip install cryptography`.
