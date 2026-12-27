import os

from fastapi import FastAPI

from app.metrics import add_metrics


def create_app() -> FastAPI:
    version = os.environ.get("APP_VERSION", "dev")
    app = FastAPI(title="launchpad-test-4", version=version)
    add_metrics(app, version)

    @app.get("/")
    def home():
        return {"service": "launchpad-test-4", "version": version, "release": 2}

    # Launchpad sends traffic only while this answers.
    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    return app


app = create_app()
