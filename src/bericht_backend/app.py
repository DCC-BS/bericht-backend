"""FastAPI application factory for the Bericht Generator backend."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from dcc_backend_common.fastapi_error_handling import inject_api_error_handler
from dcc_backend_common.fastapi_health_probes import health_probe_router
from dcc_backend_common.fastapi_health_probes.router import ServiceDependency
from dcc_backend_common.fastapi_logging_middleware import add_logging_middleware
from dcc_backend_common.logger import get_logger, init_logger
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from structlog.stdlib import BoundLogger

from bericht_backend.container import Container
from bericht_backend.routes import mail_route, stt_route, title_route
from bericht_backend.utils.app_config import AppConfig


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Release the long-lived HTTP clients on shutdown."""
    yield
    logger = get_logger("app")
    logger.info("Shutting down application, closing resources...")
    container: Container = app.state.container
    await container.whisper_service().aclose()
    await container.title_agent().close()
    logger.info("Resources closed successfully")


def _configure_container(app: FastAPI, logger: BoundLogger) -> Container:
    """Configure the dependency injection container and attach it to app state."""
    logger.debug("Configuring dependency injection container")
    container = Container()
    container.wire(modules=[stt_route, title_route, mail_route])
    container.check_dependencies()
    app.state.container = container
    logger.debug("Dependency injection configured")
    return container


def _register_health_routes(app: FastAPI, config: AppConfig) -> None:
    """Register the liveness/readiness/startup probes, including the upstream services."""
    service_dependencies: list[ServiceDependency] = [
        ServiceDependency(name="llm", health_check_url=config.llm_health_check_url, api_key=config.llm_api_key),
        ServiceDependency(name="whisper", health_check_url=config.whisper_health_check_url, api_key=config.llm_api_key),
    ]
    app.include_router(health_probe_router(service_dependencies=service_dependencies))


def _configure_cors(app: FastAPI, client_url: str, logger: BoundLogger) -> None:
    """Allow the frontend to call the API."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[client_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    logger.debug("CORS configured", origin=client_url)


def _register_routes(app: FastAPI, logger: BoundLogger) -> None:
    """Register the API routers."""
    app.include_router(stt_route.create_router())
    app.include_router(title_route.create_router())
    app.include_router(mail_route.create_router())
    logger.debug("All routers registered")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    init_logger(app_name="bericht")

    logger = get_logger("app")
    logger.info("Starting Bericht Generator API")

    app = FastAPI(
        title="Bericht Generator",
        description="API for the report generator: speech-to-text, title generation and email export",
        version="1.0.0",
        lifespan=_lifespan,
    )

    inject_api_error_handler(app)

    container = _configure_container(app=app, logger=logger)
    config = container.app_config()
    logger.info(f"AppConfig loaded: {config}")

    _register_health_routes(app=app, config=config)
    _configure_cors(app=app, client_url=config.client_url, logger=logger)
    add_logging_middleware(app, excluded_paths={"/health"})
    _register_routes(app=app, logger=logger)

    logger.info("API setup complete")
    return app


app = create_app()
