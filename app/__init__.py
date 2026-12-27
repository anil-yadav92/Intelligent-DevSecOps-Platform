import logging
import os
import time

from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from prometheus_client import Counter, Gauge, Histogram, generate_latest

db = SQLAlchemy()

HTTP_REQUESTS = Counter(
    "app_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
HTTP_DURATION = Histogram(
    "app_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
)
APP_READY = Gauge("app_ready", "Whether the application is ready")
APP_AVAILABILITY = Gauge("app_availability", "Application availability, 1 or 0")


class Deployment(db.Model):
    __tablename__ = "deployments"
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.String(100), nullable=False)
    environment = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(30), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())


class RecoveryEvent(db.Model):
    __tablename__ = "recovery_events"
    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(100), nullable=False)
    details = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())


def create_app(config=None):
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "development-only-secret"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///devsecops.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        APP_ENV=os.getenv("APP_ENV", "local"),
        APP_VERSION=os.getenv("APP_VERSION", "1.0.0"),
    )
    if config:
        app.config.update(config)

    app.logger.setLevel(logging.INFO)
    log_file = os.getenv("APP_LOG_FILE")
    if log_file and not any(
        isinstance(handler, logging.FileHandler)
        and handler.baseFilename == os.path.abspath(log_file)
        for handler in app.logger.handlers
    ):
        log_directory = os.path.dirname(log_file)
        if log_directory:
            os.makedirs(log_directory, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        app.logger.addHandler(file_handler)
    db.init_app(app)

    with app.app_context():
        if db.engine.dialect.name == "postgresql":
            with db.engine.begin() as connection:
                connection.execute(db.text("SELECT pg_advisory_xact_lock(734928102364)"))
                db.metadata.create_all(bind=connection)
        else:
            db.create_all()
    APP_READY.set(1)
    APP_AVAILABILITY.set(1)

    @app.before_request
    def start_timer():
        request._metrics_start = time.perf_counter()

    @app.after_request
    def record_metrics(response):
        start = getattr(request, "_metrics_start", time.perf_counter())
        endpoint = request.endpoint or "unknown"
        HTTP_REQUESTS.labels(request.method, endpoint, str(response.status_code)).inc()
        HTTP_DURATION.labels(request.method, endpoint).observe(time.perf_counter() - start)
        return response

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/about")
    def about():
        return render_template("about.html")

    @app.route("/health")
    def health():
        APP_AVAILABILITY.set(1)
        app.logger.info("health_check", extra={"service": "flask-app", "status": "healthy"})
        return jsonify(status="healthy", service="flask-app"), 200

    @app.route("/ready")
    def readiness():
        try:
            db.session.execute(db.text("SELECT 1"))
            APP_READY.set(1)
            return jsonify(status="ready", database="ready"), 200
        except Exception as exc:
            APP_READY.set(0)
            app.logger.error("readiness_failed", extra={"error": str(exc)})
            return jsonify(status="not_ready", database="unavailable"), 503

    @app.route("/api/status")
    def status():
        deployments = Deployment.query.order_by(Deployment.created_at.desc()).limit(10).all()
        recovery_events = RecoveryEvent.query.order_by(RecoveryEvent.created_at.desc()).limit(10).all()
        return jsonify(
            application={
                "name": "Intelligent DevSecOps Platform",
                "environment": app.config["APP_ENV"],
                "version": app.config["APP_VERSION"],
                "status": "running",
            },
            deployments=[
                {
                    "id": item.id,
                    "version": item.version,
                    "environment": item.environment,
                    "status": item.status,
                    "created_at": item.created_at.isoformat() if item.created_at else None,
                }
                for item in deployments
            ],
            recovery=[
                {
                    "id": item.id,
                    "event_type": item.event_type,
                    "details": item.details,
                    "created_at": item.created_at.isoformat() if item.created_at else None,
                }
                for item in recovery_events
            ],
        )

    @app.route("/api/deployments", methods=["POST"])
    def create_deployment():
        payload = request.get_json(silent=True) or {}
        version = payload.get("version", "").strip()
        environment = payload.get("environment", app.config["APP_ENV"]).strip()
        status = payload.get("status", "succeeded").strip()
        if not version:
            return jsonify(error="version is required"), 400
        if status not in {"succeeded", "failed", "rolling_back", "rolled_back"}:
            return jsonify(error="invalid status"), 400

        item = Deployment(version=version, environment=environment, status=status)
        db.session.add(item)
        db.session.commit()
        app.logger.info(
            "deployment_recorded",
            extra={"version": version, "environment": environment, "status": status},
        )
        return jsonify(id=item.id, version=version, environment=environment, status=status), 201

    @app.route("/api/recovery", methods=["POST"])
    def create_recovery_event():
        payload = request.get_json(silent=True) or {}
        event_type = payload.get("event_type", "").strip()
        details = payload.get("details", "").strip()
        if not event_type or not details:
            return jsonify(error="event_type and details are required"), 400
        item = RecoveryEvent(event_type=event_type, details=details)
        db.session.add(item)
        db.session.commit()
        app.logger.info(
            "recovery_recorded",
            extra={"event_type": event_type, "details": details},
        )
        return jsonify(id=item.id, event_type=event_type, details=details), 201

    @app.route("/metrics")
    def metrics():
        return generate_latest(), 200, {"Content-Type": "text/plain; version=0.0.4"}

    @app.errorhandler(404)
    def not_found(error):
        return jsonify(error="not_found", message="The requested resource does not exist"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.exception("internal_server_error")
        return jsonify(error="internal_server_error"), 500

    return app
