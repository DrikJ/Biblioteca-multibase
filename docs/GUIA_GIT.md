# Guía de Git para el equipo

El requisito pide un repositorio compartido donde se vean los commits de **todos** los integrantes. Cada quien hace sus propios commits con su usuario.

## 1. Preparar (una sola persona)

1. Crear un repositorio vacío en GitHub/GitLab (`biblioteca-multibase`) e invitar a los integrantes como colaboradores.
2. Subir el proyecto base:
   ```bash
   cd biblioteca-multibase
   git init -b main
   git add README.md .gitignore requirements.txt docs
   git commit -m "docs: README, guía de Git y dependencias"
   git remote add origin <URL>
   git push -u origin main
   ```

## 2. Cada integrante (con su propio usuario)

```bash
git clone <URL> && cd biblioteca-multibase
git config user.name  "Nombre Apellido"
git config user.email "correo-registrado-en-GitHub@ejemplo.com"
git checkout -b feature/<tu-parte>
# ...trabajar...
git add <archivos>
git commit -m "feat: <qué hiciste>"
git push -u origin feature/<tu-parte>
```
Abre un Pull Request hacia `main`; otro integrante lo revisa y lo aprueba. Usa el mismo correo que tu cuenta para que los commits aparezcan a tu nombre.

## 3. Reparto sugerido (ajústenlo al número de integrantes)

| Integrante | Rama | Archivos |
|---|---|---|
| 1 | `feature/mysql` | `db/mysql/init.sql`, `app/db/mysql.py`, `app/config.py`, servicios y rutas de autores/libros |
| 2 | `feature/prestamos-socios` | servicios de socios y préstamos, esquemas |
| 3 | `feature/mongodb` | `app/db/mongo.py`, `MongoRepo`, reseñas y eventos |
| 4 | `feature/redis` | `app/db/redis_client.py`, `RedisRepo`, reservas |
| 5 | `feature/docker-tests` | `Dockerfile`, `docker-compose.yml`, `tests/`, `scripts/smoke_test.py` |

Con 3 integrantes, agrupen: MySQL / MongoDB+Redis / Docker+pruebas. Como los archivos ya están completos, cada integrante puede crear su rama, **revisar y ejecutar su parte**, y hacer commits reales con mejoras (datos de ejemplo, validaciones, pruebas nuevas, documentación). Los commits deben reflejar trabajo real de cada quien.

## 4. Convención de mensajes

`feat:` funcionalidad · `fix:` corrección · `test:` pruebas · `docs:` documentación · `chore:` configuración.

## 5. Antes de entregar

- `git log --oneline --graph --all` debe mostrar commits de todos.
- `docker compose up --build` y `python scripts/smoke_test.py` pasan sin fallos.
- Entregar la URL del repositorio (con permisos para el profesor) en Classroom.
