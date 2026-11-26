from fastapi import FastAPI

app = FastAPI(
    title="Gestor Digital de Trámites API",
    description="Fuente única de requisitos para trámites públicos.",
    version="1.0.0",
)


@app.get("/api/health", tags=["Sistema"])
def health():
    return {"status": "ok"}
