# Deploy de FanApp API

Guía para pasar la API de `127.0.0.1:8000` a una URL pública con HTTPS, que es
lo que destraba el AAB de Cuervos.

> **Fecha objetivo:** viernes **8/1/2027** (cuando esté pago el hosting y la
> cuenta de Play).
>
> **Dominio:** `api.cuervos.app` para la API y `cuervos.app` para la web/PWA.
> La app apunta al **dominio**, no al host: así se puede migrar de Render a un
> VPS de DonWeb cambiando solo el DNS, sin recompilar ni republicar el AAB.

---

## 0. Qué hace falta

| Cosa | Estado |
|---|---|
| Repo en GitHub | `cristianBarr/fanapp-api` (falta `git push`) |
| `Dockerfile` que escucha en `$PORT` | ✅ listo |
| Migraciones automáticas al arrancar | ✅ listo (el CMD corre `alembic upgrade head`) |
| `DATABASE_URL` traducida para asyncpg | ✅ listo (`app/core/config.py`) |
| Health check profundo | ✅ `/health/db` |
| Cuenta en Render (o el hosting que elijas) | ❌ la creás vos |

## 1. Pushear el código

**Ya está pusheado** (6/12, commit `37214b1`). El remoto tiene todo, así que
Render puede leer el repo.

Cuando hagas cambios nuevos, antes de desplegar:

```powershell
cd projects\fanapp-api-main
git push origin main
```

> Si el push pide credenciales, las toma del Administrador de credenciales de
> Windows (Git Credential Manager). Si el token venció, se renueva desde
> VS Code → *Sign in with GitHub*.

## 2. Crear el servicio

1. Entrá a <https://dashboard.render.com> → **New** → **Blueprint**.
2. Elegí el repo `cristianBarr/fanapp-api`.
3. Render detecta `render.yaml` y muestra: un servicio web `cuervos-api` y una
   base `cuervos-db`. Aplicá.
4. Esperá el primer build (5–10 min: instala dependencias y corre las
   migraciones).

Si preferís no usar el blueprint, creá a mano:

- **Web Service** → runtime **Docker** → repo y rama `main`.
- **PostgreSQL** → plan Free.
- En el servicio, variable `DATABASE_URL` = *Internal Database URL* de la base.
- Variables `ENVIRONMENT=production`, `SECRET_KEY=<generada>`.
- **Health Check Path**: `/health/db`.

## 3. Verificar que quedó arriba

Reemplazá `<url>` por la que te da Render (tipo `https://cuervos-api.onrender.com`).

```powershell
# 1. vivo (no toca la base)
curl.exe -s https://<url>/health

# 2. vivo Y con base (esto que importa)
curl.exe -s https://<url>/health/db

# 3. la app pegándole a la API
curl.exe -s https://<url>/api/v1/community/posts
```

La respuesta de `/health/db` tiene que ser `{"status":"ok","database":"ok"}`.
Si devuelve 503, el detalle dice si fue DNS, credenciales o SSL.

> **La documentación interactiva (`/docs`) está apagada en producción.** En
> local sigue en `http://127.0.0.1:8000/docs`. En producción no: mostraba todos
> los endpoints a cualquiera y el contenido se carga con un script.

## 4. Cargar los datos iniciales

Las tablas las crea Alembic solo. Los datos no.

```powershell
# Contenido: equipos, partidos, tabla, noticias, plantel y auspiciantes.
# Es idempotente: correrlo dos veces actualiza, no duplica.
python scripts\seed_content.py --dry-run   # primero, para ver qué cambiaría
python scripts\seed_content.py

# El usuario admin (tiene que estar registrado antes desde la app)
python scripts\make_superuser.py --email admin@fanapp.com
```

Se edita `scripts/content.json` y se vuelve a correr. En producción, igual:
desde la Shell del panel o localmente con la `DATABASE_URL` pública en el `.env`.

> El usuario de San Lorenzo tiene que quedar con `id = 1`: la app usa
> `AppConfig.sanLorenzoTeamId`. Como `seed_content.py` crea los equipos en el
> orden del JSON, **San Lorenzo tiene que ser el primero de la lista**.

### Cuenta demo para los revisores de Play

La app pide login para La Tribuna. Si el revisor no puede entrar, rechaza la
app por "acceso restringido". Después del deploy hay que:

1. Crear la cuenta de prueba en la base de producción:
   `test@fanapp.com.ar` / `secreto123` (los datos están en
   `docs/FICHA-PLAY-STORE.md`).
2. Probarla desde el celular: login, publicar en La Tribuna, cerrar sesión.
3. Cargarla en Play Console → **Configuración de la app → Acceso a la app**, con
   el texto "La comunidad requiere cuenta. Usá estas credenciales de prueba".
4. Verificar que la cuenta **no** sea admin: si el revisor puede borrar cosas,
   mejor que no.

## 5. Apuntar la app

**No hay que tocar código ni pasar flags**: `AppConfig.apiBaseUrl` ya tiene
`https://api.cuervos.app` como valor por defecto. El build de release es:

```powershell
cd projects\cuervos
scripts\release.bat
```

Si algún día hace falta apuntar a otro host (una prueba, un staging):

```powershell
scripts\release.bat https://staging.cuervos.app
```

Y para probar en un celular contra la PC, sin publicar:

```powershell
scripts\release.bat http://192.168.0.10:8000 lan
```

### DNS

En Cloudflare (o donde esté el dominio):

| Tipo | Nombre | Valor | Proxy |
|---|---|---|---|
| CNAME | `api` | `cuervos-api.onrender.com` (o la IP del VPS) | DNS only (nube gris) al principio |
| CNAME | `www` | donde esté publicada la web/PWA | — |

> Al principio dejalo "DNS only": el proxy de Cloudflare puede interferir con
> el certificado y con el health check. Cuando todo funcione, se puede activar.

---

## Opción B: VPS de DonWeb (o cualquier VPS con Docker)

Render es lo más rápido de arrancar; el VPS conviene cuando ya hay más de un
servicio (por ejemplo, compartir la máquina con Medicita) o cuando el dólar
complica el pago mensual. La app no cambia: sigue apuntando a
`api.cuervos.app`, solo cambia a qué IP apunta ese nombre.

Ya está todo escrito en `deploy/`:

| Archivo | Para qué |
|---|---|
| `deploy/docker-compose.prod.yml` | Postgres + API + Caddy (HTTPS automático) |
| `deploy/Caddyfile` | 4 líneas: dominio y a dónde redirige |
| `deploy/.env.prod.example` | Variables a completar |

### Pasos

```bash
# 1. En el VPS (Ubuntu 22.04/24.04): Docker
curl -fsSL https://get.docker.com | sh

# 2. Código
git clone https://github.com/cristianBarr/fanapp-api.git
cd fanapp-api/deploy

# 3. Variables
cp .env.prod.example .env
nano .env        # password de Postgres y SECRET_KEY propias

# 4. Arriba
docker compose -f docker-compose.prod.yml up -d --build
```

Antes del paso 4, el DNS de `api.cuervos.app` tiene que apuntar a la IP del VPS
y los puertos **80 y 443** tienen que estar abiertos: Caddy valida el
certificado por el 80.

Verificar:

```bash
curl -s https://api.cuervos.app/health/db
docker compose -f docker-compose.prod.yml logs -f api
```

### Actualizar la API en el VPS

```bash
git pull
cd deploy
docker compose -f docker-compose.prod.yml up -d --build
```

### Backup de la base (hacelo, no lo dejes para después)

```bash
# Copia comprimida del dump, todos los días a las 3 AM
echo '0 3 * * * docker exec deploy-db-1 pg_dump -U cuervos cuervos | gzip > /root/backups/cuervos-$(date +\%F).sql.gz' | crontab -
```

> El nombre del contenedor puede variar (`docker ps` lo muestra). Un backup que
> nunca se restauró no es un backup: probá el `gunzip` y el `psql` una vez.

### Caddy en lugar de nginx

Caddy pide y renueva el certificado de Let's Encrypt solo. Con nginx haría
falta certbot, un cron de renovación y acordarse de recargar nginx: tres cosas
que fallan calladas a los 90 días. Para una sola API no hay motivo para eso.

---

## Probar la imagen en tu PC antes de subirla

La imagen es la misma que va a correr en el VPS. Conviene validarla antes de
pagar el hosting: si el `Dockerfile` tiene un error, mejor descubrirlo acá.

```powershell
# 1. Construir (con el Postgres local ya levantado: docker compose up -d)
docker build -t cuervos-api:local .

# 2. Correr en modo producción, apuntando al Postgres del host
docker run --rm -p 8004:8000 `
  -e ENVIRONMENT=production `
  -e SECRET_KEY=clave-de-prueba-con-mas-de-32-caracteres `
  -e DATABASE_URL=postgresql://fanapp_user:fanapp_password@host.docker.internal:5432/fanapp_db `
  cuervos-api:local
```

`host.docker.internal` es la forma de llegar a la PC desde adentro del
contenedor (Docker Desktop en Windows).

Qué tiene que pasar:

| Ruta | Resultado esperado |
|---|---|
| `/health/db` | `200` con `{"status":"ok","database":"ok"}` |
| `/docs` | **`404`** — en producción la documentación está apagada |
| `/api/v1/matches` | `200` con los partidos que cargaste |

En el arranque, el log tiene que mostrar la línea de `alembic` (corre las
migraciones) y después `Uvicorn running on http://0.0.0.0:8000`.

> **Verificado el 6/12/2026**: imagen construida (572 MB), migraciones
> aplicadas, `/health/db` en 200 y `/docs` en 404.

---

## Costos y trampas del plan free de Render

| Tema | Qué pasa | Qué hacer |
|---|---|---|
| Suspensión por inactividad | A los 15 min sin tráfico el servicio duerme. El primer request tarda ~50 s. | Aceptable para probar. Para producción real, plan pago (USD 7/mes) |
| Base free | La instancia free de Postgres se **borra a los 90 días**. | Para algo permanente: Neon free (no expira) o plan pago |
| Un solo request a la vez | El free tiene poca memoria (512 MB) | Si se cae por OOM, subir de plan |
| Migraciones al arrancar | Corren en cada boot | Con una sola instancia está bien; con varias, usar un paso de release |

### Si usás Neon para la base

Neon entrega `postgresql://...?sslmode=require&channel_binding=require`. No hace
falta tocarla: `normalize_database_url()` traduce `sslmode` a `ssl` y descarta
`channel_binding` (que asyncpg no entiende). Poné esa cadena en `DATABASE_URL` y
listo.

---

## Problemas comunes en el primer deploy

| Síntoma | Causa | Solución |
|---|---|---|
| El servicio arranca y muere enseguida | Uvicorn escuchando en el puerto equivocado | Ya está resuelto: el CMD usa `$PORT` |
| `invalid connection option "sslmode"` | asyncpg no habla libpq | Ya está resuelto en `normalize_database_url()` |
| `ValueError: Falta DATABASE_URL o ... POSTGRES_*` | No hay ninguna config de base | Cargar `DATABASE_URL` en el panel |
| `ValueError: En producción SECRET_KEY ...` | Clave JWT corta | `SECRET_KEY` con 32+ caracteres (Render la genera) |
| `/health` da 200 pero la app dice error | La base está mal, no el proceso | Mirar `/health/db` |
| CORS bloquea la web | `CORS_ORIGINS` no incluye el dominio | Agregar el dominio real separado por coma |
