# Gestor Digital de Trámites Públicos

## Participantes

- Jorge Rincón

## Descripción del proyecto

Los requisitos de los trámites están dispersos, cambian según el caso y obligan a consignar
documentos que el propio Estado ya emitió. El resultado son viajes perdidos y solicitudes
rechazadas.

Esta aplicación es una fuente única y versionada de requisitos: el ciudadano busca un
trámite, responde de 2 a 4 preguntas, ve solo lo que le aplica, sabe qué documentos ya tiene
el Estado y genera un comprobante con QR verificable en taquilla. Cada institución mantiene
sus requisitos desde un acceso con usuario y clave.

> Los nombres de instituciones y trámites son reales. Los requisitos, costos, plazos,
> oficinas y registros de interoperabilidad son **datos de ejemplo** y deben confirmarse con
> las fuentes oficiales.

## Alcance

**Implementado**

- Catálogo agrupado por institución y buscador por palabras clave (sin acentos ni números).
- Ficha técnica: tiempo de respuesta, costo, vigencia, canal y oficinas.
- Preguntas condicionales y lista de requisitos según el caso.
- Interoperabilidad simulada en un servicio independiente, con la cédula o RIF opcional.
- Lista guardada con precarga de documentos (PDF, JPG o PNG, hasta 5 MB).
- Comprobante con QR y PDF, firmado y verificable.
- Acceso institucional: crear trámites, publicar versiones, historial y bitácora.
- 5 trámites de 4 instituciones como datos semilla.

**Fuera de alcance y limitaciones**

- No hay conexión con servicios reales del Estado ni antivirus para los archivos.
- El ciudadano no se autentica: quien escriba un documento ajeno puede ver cuáles figuran
  consignados y crear una lista a su nombre. En producción haría falta verificar identidad y
  consentimiento.
- La precarga no se revisa ni se puede descargar desde la web.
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

| Documento      | Registros simulados                                  |
|----------------|------------------------------------------------------|
| `V-12345678`   | Cédula, RIF y partida vigentes; pasaporte vencido    |
| `V-23456789`   | Cédula vigente; RIF vencido                          |
| `V-34567890`   | Menor de edad: cédula y partida                      |
| `E-81234567`   | Extranjero: cédula y pasaporte                       |
| `J-31234567-8` | Empresa: RIF                                         |

**Recorrido de demostración**

1. Busque «viaje», abra *Pasaporte*, responda *Mayor de edad* y *Renovación* con `V-12345678`.
2. La cédula aparece en *Ya consignado*; el pasaporte vencido sigue por consignar.
3. Guarde la lista, cargue un PDF, genere el comprobante y abra la verificación.
4. En *Acceso institucional* entre como `saime`, agregue un requisito a *Pasaporte* y publique.
5. Vuelva a la lista anterior: avisa que los requisitos cambiaron.

## Recursos de terceros

- Librerías de código abierto: FastAPI, Pydantic, Starlette, Uvicorn, SQLAlchemy, HTTPX,
  fpdf2, segno, React, React DOM, React Router y Vite.
- Imágenes de Docker: `python:3.13-slim`, `node:22-alpine`, `nginx:1.27-alpine`.
- Logo del Gobierno y MinCyT: tomado del instructivo oficial del Hackathon.
- Tipografías del sistema. `/docs` carga Swagger UI desde un CDN.
- Asistente de inteligencia artificial usado en el desarrollo: Claude Code.
