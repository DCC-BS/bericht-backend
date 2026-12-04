"""The app factory wires every route and the health probes."""


def test_create_app_registers_routes():
    # Imported here so the dummy env from conftest is in place before the
    # container is constructed as a side effect of the import.
    from bericht_backend.app import create_app

    app = create_app()
    paths = app.openapi()["paths"]

    assert "/stt" in paths
    assert "/title" in paths
    assert "/send" in paths
    assert "/health/liveness" in paths
