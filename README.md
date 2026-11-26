# Gestor Digital de Trámites Públicos

## Participantes

- Jorge Rincón, desarrollador

## Descripción del proyecto

Los requisitos de los trámites están dispersos, cambian según el caso y obligan a consignar
documentos que el propio Estado ya emitió. El resultado son viajes perdidos y solicitudes
rechazadas.

Esta aplicación es una fuente única y versionada de requisitos: el ciudadano busca un
trámite, responde de 2 a 4 preguntas y ve solo lo que le aplica. Con su cuenta, creada en
persona en SAIME, sabe qué documentos ya tiene el Estado, carga los suyos, genera un
comprobante con QR y consigna la solicitud. La institución la aprueba o la rechaza, y mantiene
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
- Consignación (permite documentos faltantes, con confirmación) y revisión por la institución:
  aprobar, o rechazar con motivo para corregir y reenviar.
- Requisitos que se entregan físicos (como el pasaporte anterior) marcados como
  *Presentar en taquilla*, sin opción de cargar archivo.
- Una sola solicitud en revisión por trámite; si los requisitos cambian antes de consignar,
  se debe generar una lista nueva.
- Comprobante con QR y PDF, firmado y verificable.
- Acceso institucional: crear trámites, publicar versiones, historial y bitácora.
- 5 trámites de 4 instituciones como datos semilla.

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

### Con Docker

```bash
git clone <URL_DEL_PROYECTO>
cd gestor-tramites
cp .env.example .env      # opcional
docker compose up --build
```

- Aplicación: <http://localhost:8081>
- API (Swagger / OpenAPI): <http://localhost:8081/docs>
- Reiniciar los datos: `docker compose down -v`

Para escanear el QR desde un teléfono, defina `PUBLIC_URL=http://<IP-del-PC>:8081` en `.env`.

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

## Datos de prueba

| Usuario | Clave              | Alcance                 |
|---------|--------------------|-------------------------|
| `admin` | `Admin2026!`       | Todas las instituciones |
| `saime` | `Funcionario2026!` | Solo SAIME              |

Los ciudadanos no vienen precargados: se crean desde *Acceso institucional → Ciudadanos*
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

1. Funcionario: *Acceso institucional* con `saime` → *Ciudadanos* → cree la cuenta
   `V-12345678` y copie la clave temporal.
2. Ciudadano: *Ingresar* con ese documento y la clave temporal, y cree su propia clave.
3. Busque «viaje», abra *Pasaporte*, responda *Mayor de edad* y *Renovación*: la cédula sale en
   *Ya consignado* y el pasaporte anterior en *Presentar en taquilla*.
4. Guarde la lista, cargue un PDF, genere el comprobante y pulse *Consignar*.
5. Funcionario: *Solicitudes* → *Revisar* → *Ver archivo* → rechace con un motivo.
6. Ciudadano: *Mi cuenta* muestra el motivo; corrija, consigne de nuevo y apruebe desde SAIME.
7. Revise la *Bitácora*, y publique un cambio de requisitos en *Trámites*.

## Arquitectura

```mermaid
flowchart LR
    C[Ciudadano] & F[Funcionario] --> N[nginx + React]
    N -- /api --> B[Backend FastAPI]
    B --> DB[(SQLite)]
    B --> U[(Archivos cargados)]
    B -- HTTP + clave --> I[Interoperabilidad simulada]
```

Solo nginx se publica; el backend y la interoperabilidad quedan en la red interna de Docker.

### Flujo de interoperabilidad

```mermaid
sequenceDiagram
    actor C as Ciudadano
    participant B as Backend
    participant I as Interoperabilidad (simulada)
    C->>B: Respuestas (y token, si inició sesión)
    B->>B: Selecciona los requisitos que aplican
    alt Con sesión: usa el documento de la cuenta
        B->>I: GET /citizens/{documento}/records
        alt Responde
            I-->>B: Estado de cada documento
            B-->>C: Los VIGENTE como "Ya consignado"
        else No responde
            B-->>C: Todo "Por consignar", con aviso
        end
    else Sin sesión
        B-->>C: Todo "Por consignar"
    end
```

El servicio simulado devuelve solo el estado de cada documento, sin datos personales.

### Cuentas y consignación

```mermaid
sequenceDiagram
    actor C as Ciudadano
    actor F as Funcionario SAIME
    participant B as Backend
    actor I as Funcionario de la institución
    C->>F: Presenta su cédula en la oficina
    F->>B: Crea la cuenta
    B-->>F: Clave temporal (una sola vez)
    C->>B: Ingresa y cambia la clave
    C->>B: Carga documentos y consigna
    I->>B: Revisa archivos (queda en bitácora)
    I->>B: Aprueba, o rechaza con motivo
    B-->>C: Estado de la solicitud
```

Estados: `DRAFT` → `SUBMITTED` → `APPROVED`, o `REJECTED` → (corrige) → `SUBMITTED`.

### Modelo de datos (DER)

```mermaid
erDiagram
    institutions ||--o{ offices : tiene
    institutions ||--o{ procedures : ofrece
    institutions |o--o{ users : emplea
    procedures ||--|{ procedure_versions : versiona
    procedure_versions ||--o{ checklists : origina
    checklists ||--|{ checklist_items : contiene
    users ||--o{ user_sessions : abre
    citizens ||--o{ checklists : consigna
    citizens ||--o{ citizen_sessions : abre

    institutions { int id PK
        string acronym
        string name }
    offices { int id PK
        int institution_id FK
        string name
        string address
        string hours }
    procedures { int id PK
        int institution_id FK
        string slug
        string name
        string category
        string keywords }
    procedure_versions { int id PK
        int procedure_id FK
        int number
        string cost
        string channel
        json questions
        json requirements
        string change_note
        string published_by }
    checklists { uuid id PK
        int version_id FK
        string document_id
        json answers
        int citizen_id FK
        string status
        string reason
        string reviewed_by
        string code
        string signature }
    checklist_items { int id PK
        string checklist_id FK
        string name
        string verified_by
        string file_sha256 }
    citizens { int id PK
        string document_id
        string name
        string password_hash
        bool must_change_password
        string created_by }
    citizen_sessions { string token_hash PK
        int citizen_id FK
        datetime expires_at }
    users { int id PK
        int institution_id FK
        string username
        string password_hash }
    user_sessions { string token_hash PK
        int user_id FK
        datetime expires_at }
    audit_log { int id PK
        string username
        string action
        string detail }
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
| POST | `/api/checklists/{id}/submit` | Consignar (con sesión) |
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
