from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import auth, citizen_auth

from .rate_limit import ApiRateLimitMiddleware
from .routers import accounts, admin, catalog, checklists, review
from .seed import seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed()  # creates tables and loads example data on first start
    yield


app = FastAPI(
    title="Gestor Digital de Trámites API",
    description="Fuente única de requisitos para trámites públicos.",
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(ApiRateLimitMiddleware)


@app.get("/api/health", tags=["Sistema"])
def health():
    return {"status": "ok"}


app.include_router(catalog.router)
app.include_router(checklists.router)
app.include_router(auth.router)
app.include_router(citizen_auth.router)
app.include_router(admin.router)
app.include_router(accounts.router)
app.include_router(review.router)
