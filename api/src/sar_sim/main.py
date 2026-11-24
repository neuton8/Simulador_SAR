"""FastAPI application."""

import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sar_sim.core.catalog import load_catalog
from sar_sim.routers import catalog, datasets, primitives, processing, stages, system

DEFAULT_CORS_ORIGINS = "http://localhost:3000"


def create_app() -> FastAPI:
    """Build the application with its routers, CORS and error handling."""
    load_catalog()
    app = FastAPI(title="SAR Simulator API")
    origins = [
        o.strip()
        for o in os.environ.get("SAR_SIM_CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
        if o.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    app.include_router(catalog.router)
    app.include_router(primitives.router)
    app.include_router(stages.router)
    app.include_router(processing.router)
    app.include_router(datasets.router)
    app.include_router(system.router)
    return app


app = create_app()
