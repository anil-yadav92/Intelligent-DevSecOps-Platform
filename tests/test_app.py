import pytest

from app import create_app, db


@pytest.fixture()
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret",
    })
    yield application
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Project Dashboard" in response.data
    assert b'id="deployment-form"' in response.data
    assert b'id="recovery-form"' in response.data


def test_about_page(client):
    response = client.get("/about")
    assert response.status_code == 200
    assert b"Intelligent DevSecOps Automation Platform" in response.data


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_configured_log_file_records_application_events(tmp_path, monkeypatch):
    log_file = tmp_path / "logs" / "app.log"
    monkeypatch.setenv("APP_LOG_FILE", str(log_file))
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret",
    })
    handler = next(
        handler
        for handler in application.logger.handlers
        if getattr(handler, "baseFilename", None) == str(log_file)
    )
    try:
        application.test_client().get("/health")
        handler.flush()
        assert "health_check" in log_file.read_text(encoding="utf-8")
    finally:
        application.logger.removeHandler(handler)
        handler.close()
        with application.app_context():
            db.session.remove()
            db.engine.dispose()


def test_readiness_endpoint(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.get_json()["database"] == "ready"


def test_status_api(client):
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.get_json()
    assert data["application"]["name"] == "Intelligent DevSecOps Platform"
    assert "deployments" in data
    assert "recovery" in data


def test_create_deployment_and_verify_history(app, client):
    response = client.post(
        "/api/deployments",
        json={"version": "1.2.3", "environment": "test", "status": "succeeded"},
    )
    assert response.status_code == 201
    assert response.get_json()["version"] == "1.2.3"

    status = client.get("/api/status").get_json()
    assert status["deployments"][0]["version"] == "1.2.3"


def test_sqlite_records_survive_app_restart(tmp_path):
    database_file = tmp_path / "persistent.sqlite"
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_file}",
        "SECRET_KEY": "test-secret",
    }
    first_app = create_app(config)
    second_app = None
    try:
        response = first_app.test_client().post(
            "/api/deployments",
            json={"version": "persisted-version", "environment": "test"},
        )
        assert response.status_code == 201

        second_app = create_app(config)
        status = second_app.test_client().get("/api/status").get_json()
        assert status["deployments"][0]["version"] == "persisted-version"
        assert database_file.exists()
    finally:
        for application in (first_app, second_app):
            if application is not None:
                with application.app_context():
                    db.session.remove()
                    db.engine.dispose()


def test_create_deployment_requires_version(client):
    response = client.post("/api/deployments", json={"environment": "test"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_recovery_event(client):
    response = client.post(
        "/api/recovery",
        json={"event_type": "pod_restart", "details": "Restarted unhealthy pod"},
    )
    assert response.status_code == 201
    assert response.get_json()["event_type"] == "pod_restart"


def test_create_recovery_requires_both_fields(client):
    response = client.post("/api/recovery", json={"event_type": "pod_restart"})
    assert response.status_code == 400


def test_metrics_endpoint(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"app_http_requests_total" in response.data


def test_unknown_route_returns_json_404(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"
