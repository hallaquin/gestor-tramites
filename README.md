# Gestor Digital de Trámites Públicos

## 🎬 Video de presentación

**[▶ Ver el video (2:46)](docs/presentacion.mp4)** · [Diapositivas en PDF](docs/presentacion.pdf)

![Video de presentación del Gestor Digital de Trámites](docs/presentacion.mp4)

## Participantes

- Jorge Rincón, desarrollador

## Descripción del proyecto

Los requisitos de los trámites están dispersos, cambian según el caso y obligan a consignar
documentos que el propio Estado ya emitió. El resultado son viajes perdidos y solicitudes
rechazadas.

Esta aplicación es una fuente única y versionada de requisitos: el ciudadano busca un
trámite, responde de 2 a 4 preguntas y ve solo lo que le aplica. Con su cuenta, creada en
persona en SAIME, sabe qué documentos ya tiene el Estado, carga los suyos, genera un
comprobante con QR y envía la solicitud. La institución la aprueba o la rechaza, y mantiene
sus requisitos actualizados desde su propio acceso.

> Los nombres de instituciones y trámites son reales. Los requisitos, costos, plazos,
> oficinas y registros de interoperabilidad son **datos de ejemplo** y deben confirmarse con
> las fuentes oficiales.

## Alcance

**Implementado**

- Catálogo agrupado por institución y buscador por palabras clave (sin acentos ni números).
- Ficha técnica: tiempo de respuesta, costo, vigencia, canal y oficinas.
- Preguntas condicionales y lista de requisitos según el caso.
- Cuentas de ciudadano creadas por un funcionario de SAIME tras ver la cédula física, con
  clave temporal que debe cambiarse al primer ingreso.
- Interoperabilidad simulada en un servicio independiente, solo con el documento de la sesión.
- Lista guardada con precarga de documentos (PDF, JPG o PNG, hasta 5 MB).
- Envío de la solicitud (permite documentos faltantes, con confirmación) y revisión por la institución:
  aprobar, o rechazar con motivo para corregir y reenviar.
- Requisitos que se entregan físicos (como el pasaporte anterior) marcados como
  *Lleve a la oficina*, sin opción de cargar archivo.
- Una sola solicitud en revisión por trámite; si los requisitos cambian antes de enviarla,
  se debe generar una lista nueva.
- Comprobante con QR y PDF, firmado y verificable.
- Acceso institucional: crear trámites, publicar versiones, historial y bitácora.
- 5 trámites de 4 instituciones como datos semilla.
- Validación de lo que se escribe, también en el panel institucional, con mensajes en español.
- Accesibilidad: letra grande, botones amplios, bordes visibles y palabras sencillas.

**Fuera de alcance y limitaciones**

- No hay conexión con servicios reales del Estado.
- La identidad depende de que el funcionario verifique la cédula; no hay verificación remota
  ni recuperación de clave por correo.
- Los archivos se guardan sin cifrar en el servidor y no se analizan con antivirus.
- El ciudadano no recibe avisos: debe entrar a ver el estado.
- Fallar la clave de otra persona a propósito bloquea su ingreso durante 15 minutos.
- No se puede ocultar ni eliminar un trámite, ni cambiar su nombre o palabras clave después
  de crearlo. No hay gestión de usuarios u oficinas desde la interfaz.
- SQLite y límites de peticiones en memoria, para un solo proceso.
- Sin HTTPS en la versión local, y los contenedores corren como usuario `root`.

## Requerimientos del sistema

- **Con Docker (recomendado):** Docker 24+ y Docker Compose v2.
- **Sin Docker:** Python 3.11+ (probado con 3.13) y Node.js 20+ (probado con 22).

| Variable                | Por defecto             | Descripción                                |
|-------------------------|-------------------------|--------------------------------------------|
| `PUBLIC_URL`            | `http://localhost:8081` (Docker), `:5174` en local | Dirección del QR |
| `ADMIN_PASSWORD`        | `Admin2026!`            | Clave inicial de `admin`                   |
| `OFFICIAL_PASSWORD`     | `Funcionario2026!`      | Clave inicial de `saime`                   |
| `SECRET_KEY`            | se genera               | Llave de firma de los comprobantes         |
| `INTEROP_API_KEY`       | `interop-demo-key`      | Clave entre backend e interoperabilidad    |
| `INTEROP_URL`           | `http://localhost:8002` | Servicio de interoperabilidad              |
| `RATE_LIMIT_PER_MINUTE` | `300`                   | Peticiones por minuto por IP               |
| `MAX_FAILED_LOGINS`     | `5`                     | Intentos fallidos antes del bloqueo        |
| `LOGIN_LOCKOUT_MINUTES` | `15`                    | Duración del bloqueo                       |
| `SESSION_HOURS`         | `8`                     | Duración de la sesión institucional        |

## Instalación y despliegue

### Preparar un equipo desde cero

Con Docker solo hacen falta Git, Docker y Compose. En Canaima, Debian, Ubuntu o Mint:

```bash
sudo apt update
sudo apt install git docker.io docker-compose
sudo systemctl enable --now docker
sudo usermod -aG docker $USER   # cerrar sesión y volver a entrar
```

El grupo `docker` da permisos equivalentes a administrador; en un equipo compartido, omita esa línea
y anteponga `sudo` a los comandos de Docker. Si `docker compose` no existe, la distribución trae la
versión anterior, `docker-compose` (con guion), con la que este proyecto no se ha probado.

### Con Docker

```bash
git clone https://gitlab.nube.gob.ve/desarrollo-de-productos-minimos-viables-de-software/zulia/34088147/repositorio_tramites.git
cd repositorio_tramites
cp .env.example .env      # opcional
docker compose up --build
```

Si la construcción no logra descargar dependencias (por ejemplo, con una VPN activa), use
`BUILD_NETWORK=host docker compose up --build`.

- Aplicación: <http://localhost:8081>
- API (Swagger / OpenAPI): <http://localhost:8081/docs>
- Reiniciar los datos: `docker compose down -v`

Para escanear el QR desde un teléfono, defina `PUBLIC_URL=http://<IP-del-PC>:8081` en `.env`.

### Datos de demostración

Con el sistema en marcha, este comando carga datos ficticios (cuentas ciudadanas y solicitudes en revisión, aprobada y rechazada).
Requiere Python 3 en el equipo:

```bash
python3 scripts/demo_data.py
```

Para empezar de cero: `docker compose down -v` y volver a levantar.

### Si Docker no puede crear la red (Canaima GNU/Linux)

Si al levantar aparece `failed to create network ... iptables failed`, use el archivo que trabaja
con la red del equipo y no crea redes de Docker:

```bash
docker compose -f docker-compose.host.yml up --build
```

La aplicación queda igualmente en <http://localhost:8081>. Para detenerla:
`docker compose -f docker-compose.host.yml down`. Esta modalidad es solo para Linux.

### Sin Docker

```bash
# Preparación
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt

# Terminal 1: interoperabilidad simulada
cd interop && ../backend/.venv/bin/uvicorn main:app --port 8002

# Terminal 2: backend
cd backend && .venv/bin/uvicorn app.main:app --port 8001

# Terminal 3: aplicación en http://localhost:5174
cd frontend && npm install && npm run dev -- --port 5174
```

### Pruebas

```bash
docker compose run --rm --no-deps -v "$PWD/backend/tests:/app/tests:ro" backend python -m unittest discover -s tests -t .
```

En equipos donde Docker no puede crear redes, agregue `-f docker-compose.host.yml` después de
`docker compose`.

## Datos de prueba

| Usuario | Clave              | Alcance                 |
|---------|--------------------|-------------------------|
| `admin` | `Admin2026!`       | Todas las instituciones |
| `saime` | `Funcionario2026!` | Solo SAIME              |

Los ciudadanos no vienen precargados: se crean desde *Funcionarios → Ciudadanos*
con `saime` (o `admin`). Documentos con registros simulados:

| Documento      | Registros simulados                                  |
|----------------|------------------------------------------------------|
| `V-12345678`   | Cédula, RIF y partida vigentes; pasaporte vencido    |
| `V-23456789`   | Cédula vigente; RIF vencido                          |
| `V-34567890`   | Menor de edad: cédula y partida                      |
| `E-81234567`   | Extranjero: cédula y pasaporte                       |
| `J-31234567-8` | Empresa: RIF                                         |

**Recorrido de demostración**

Use dos ventanas: una para el funcionario y otra para el ciudadano.

1. Funcionario: *Funcionarios* con `saime` → *Ciudadanos* → cree la cuenta
   `V-12345678` y copie la clave temporal.
2. Ciudadano: *Ingresar* con ese documento y la clave temporal, y cree su propia clave.
3. Busque «viaje», abra *Pasaporte*, responda *Mayor de edad* y *Renovación*, y pulse *Ver qué necesito*:
   la cédula sale en *Ya lo tenemos* y el pasaporte anterior en *Lleve a la oficina*.
4. Pulse *Guardar y subir documentos*, suba un PDF con *Subir foto o PDF*, genere el comprobante y
   pulse *Enviar*.
5. Funcionario: *Solicitudes* → *Revisar* → *Ver archivo* → rechace con un motivo.
6. Ciudadano: *Mi cuenta* muestra el motivo; corrija, envíe de nuevo y apruebe desde SAIME.
7. Revise la *Bitácora*, y publique un cambio de requisitos en *Trámites*.

## Arquitectura

```text
Ciudadano ──┐
            ├──► nginx + React ── /api ──► Backend FastAPI
Funcionario ┘                                    │
                                                 ├──► SQLite
                                                 ├──► Archivos cargados
                                                 └── HTTP + clave ──► Interoperabilidad simulada
```

Solo nginx se publica; el backend y la interoperabilidad quedan en la red interna de Docker.

### Flujo de interoperabilidad

```text
1. Ciudadano ─► Backend            Respuestas (y token, si inició sesión)
2. Backend                         Selecciona los requisitos que aplican

   CON SESIÓN (usa el documento de la cuenta):
3. Backend ─► Interoperabilidad    GET /citizens/{documento}/records

     Si responde:
4.     Interoperabilidad ─► Backend    Estado de cada documento
5.     Backend ─► Ciudadano            Los VIGENTE salen como "Ya lo tenemos"

     Si no responde:
4.     Backend ─► Ciudadano            Todo "Usted debe traer", con aviso

   SIN SESIÓN:
3. Backend ─► Ciudadano            Todo "Usted debe traer"
```

El servicio simulado devuelve solo el estado de cada documento, sin datos personales.

### Cuentas y envío de solicitudes

```text
1. Ciudadano ─► Funcionario SAIME     Presenta su cédula en la oficina
2. Funcionario SAIME ─► Backend       Crea la cuenta
3. Backend ─► Funcionario SAIME       Clave temporal (una sola vez)
4. Ciudadano ─► Backend               Ingresa y cambia la clave
5. Ciudadano ─► Backend               Carga documentos y envía
6. Institución ─► Backend             Revisa archivos (queda en bitácora)
7. Institución ─► Backend             Aprueba, o rechaza con motivo
8. Backend ─► Ciudadano               Estado de la solicitud
```

Estados: `DRAFT` → `SUBMITTED` → `APPROVED`, o `REJECTED` → (corrige) → `SUBMITTED`.

### Modelo de datos (DER)

```text
RELACIONES (1 ──< N significa "uno a muchos")

institutions ──< offices
institutions ──< procedures ──< procedure_versions ──< checklists ──< checklist_items
institutions ──< users ──< user_sessions            (users.institution_id es opcional)
citizens     ──< checklists
citizens     ──< citizen_sessions
audit_log        (sin relaciones)

TABLAS (PK: llave primaria, FK: llave foránea)

institutions        id PK, acronym, name
offices             id PK, institution_id FK, name, address, hours
procedures          id PK, institution_id FK, slug, name, category, keywords
procedure_versions  id PK, procedure_id FK, number, cost, channel,
                    questions (json), requirements (json), change_note, published_by
checklists          id PK (uuid), version_id FK, document_id, answers (json),
                    citizen_id FK, status, reason, reviewed_by, code, signature
checklist_items     id PK, checklist_id FK, name, verified_by, file_sha256
citizens            id PK, document_id, name, password_hash, must_change_password,
                    created_by
citizen_sessions    token_hash PK, citizen_id FK, expires_at
users               id PK, institution_id FK, username, password_hash
user_sessions       token_hash PK, user_id FK, expires_at
audit_log           id PK, username, action, detail
```

### Reglas condicionales

Las preguntas y los requisitos de cada versión se guardan en JSON y se validan antes de
almacenarse (de 2 a 4 preguntas, sin repetidos, sin campos desconocidos y con condiciones que
apunten a opciones existentes).

```json
{ "name": "Pasaporte anterior", "document_code": "PASAPORTE", "accepts_upload": true,
  "conditions": { "solicitud": ["renovacion"] } }
```

Un requisito sin condiciones aplica siempre. Las opciones de una misma pregunta se combinan
con **O**; preguntas distintas, con **Y**.

### Seguridad e integridad

- Versiones inmutables, con autor, fecha y motivo. No se publica una versión sin cambios.
- Comprobante firmado con HMAC-SHA256: si cambia un dato o un archivo, deja de ser válido. La
  verificación muestra el documento enmascarado.
- Claves con `scrypt`; sesiones con vencimiento (solo se guarda el hash del token); cada
  funcionario limitado a su institución; bitácora de cambios.
- Cada ciudadano accede solo a lo suyo (lo ajeno responde "no encontrado") y la consulta a
  otros entes usa el documento de su sesión, nunca uno escrito.
- Solo SAIME o el administrador crean cuentas; solo la institución del trámite ve la solicitud
  y sus archivos, que se descargan (no se muestran en el navegador). Crear cuentas, abrir
  archivos y decidir queda en la bitácora.
- El funcionario que revisa ve el nombre y el documento completos del solicitante, porque debe
  identificarlo.
- Archivos bloqueados mientras la solicitud está en revisión o aprobada.
- Bloqueo de 15 minutos tras 5 claves erradas y 300 peticiones por minuto por IP.
- Archivos validados por tamaño, extensión y contenido real, y renombrados al azar.
- Cabeceras `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options` y
  `Referrer-Policy`.
- `/docs` es público a propósito, como documentación de la API.

### API principal

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/procedures?q=` | Catálogo y búsqueda |
| GET | `/api/procedures/{slug}` | Ficha y preguntas |
| POST | `/api/procedures/{slug}/requirements` | Requisitos según el caso |
| POST | `/api/citizen/login`, `password`, `logout` | Cuenta del ciudadano |
| GET | `/api/citizen/checklists` | Mis solicitudes (con sesión) |
| POST | `/api/procedures/{slug}/checklists` | Guardar lista (con sesión) |
| POST | `/api/checklists/{id}/submit` | Enviar la solicitud (con sesión) |
| POST | `/api/admin/citizens`, `citizens/reset` | Crear cuenta o restablecer clave (SAIME) |
| GET | `/api/admin/applications`, `{id}` | Solicitudes recibidas (con sesión) |
| GET | `/api/admin/applications/{id}/items/{item}/file` | Abrir un archivo (con sesión) |
| POST | `/api/admin/applications/{id}/decision` | Aprobar o rechazar (con sesión) |
| GET | `/api/checklists/{id}` | Consultar lista |
| POST/DELETE | `/api/checklists/{id}/items/{item}/file` | Cargar o quitar archivo |
| POST | `/api/checklists/{id}/receipt` | Generar comprobante |
| GET | `/api/checklists/{id}/receipt.pdf`, `qr.png` | PDF y QR |
| GET | `/api/verify/{code}?s=` | Verificar comprobante |
| POST | `/api/admin/login`, `logout` | Sesión institucional |
| GET/POST | `/api/admin/procedures` | Listar o crear (con sesión) |
| GET | `/api/admin/procedures/{id}` | Contenido e historial (con sesión) |
| POST | `/api/admin/procedures/{id}/versions` | Publicar versión (con sesión) |
| GET | `/api/admin/institutions`, `audit` | Instituciones y bitácora (con sesión) |

## Recursos de terceros

- Librerías de código abierto: FastAPI, Pydantic, Starlette, Uvicorn, SQLAlchemy, HTTPX,
  fpdf2, segno, React, React DOM, React Router y Vite.
- Imágenes de Docker: `python:3.13-slim`, `node:22-alpine`, `nginx:1.27-alpine`.
- Logo del Gobierno y MinCyT: tomado del instructivo oficial del Hackathon.
- Tipografías del sistema. `/docs` carga Swagger UI desde un CDN.
- Asistente de inteligencia artificial usado en el desarrollo: Claude Code.

## Presentación

- [Diapositivas en PDF](docs/presentacion.pdf) ([versión editable](docs/presentacion.pptx))
- Generadas con python-pptx y LibreOffice, con asistencia de Claude Code.
- [Video](docs/presentacion.mp4): voz del participante; demostración grabada de la aplicación real
  con un guion automatizado, montada con ffmpeg y con reducción de ruido RNNoise
  ([modelo](https://github.com/GregorR/rnnoise-models)), con asistencia de Claude Code.
