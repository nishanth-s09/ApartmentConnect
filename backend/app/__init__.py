"""ApartmentConnect Flask application factory."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from flask import Flask, g, send_from_directory

from app.cli import register_cli_commands
from app.config import CONFIG_MAP
from app.core.authz import load_current_session
from app.core.csrf import validate_csrf
from app.core.security import apply_security_headers
from app.errors import error_response, register_error_handlers
from app.extensions import db, limiter, migrate
from app.services.scheduler import init_scheduler


def _import_models() -> None:
    """Import all Phase 1A models so SQLAlchemy metadata & Alembic detect them."""
    from app.modules.audit import models as _audit_models  # noqa: F401
    from app.modules.auth import models as _auth_models  # noqa: F401
    from app.modules.contact import models as _contact_models  # noqa: F401
    from app.modules.files import models as _files_models  # noqa: F401
    from app.modules.notifications import models as _notif_models  # noqa: F401
    from app.modules.property import models as _prop_models  # noqa: F401
    from app.modules.notices import models as _notices_models  # noqa: F401
    from app.modules.staff import models as _staff_models  # noqa: F401
    from app.modules.complaints import models as _complaints_models  # noqa: F401
    from app.modules.facilities import models as _facilities_models  # noqa: F401
    from app.modules.payments import models as _payments_models  # noqa: F401

def _register_blueprints(app: Flask) -> None:
    from app.modules.analytics.routes import analytics_bp
    from app.modules.audit.routes import audit_bp
    from app.modules.auth.routes import auth_bp
    from app.modules.contact.routes import contact_bp
    from app.modules.files.routes import files_bp
    from app.modules.notifications.routes import notifications_bp
    from app.modules.notices.routes import notices_bp
    from app.modules.complaints.routes import complaints_bp
    from app.modules.facilities.routes import facilities_bp
    from app.modules.payments.routes import payments_bp
    from app.modules.property.routes import property_bp
    from app.modules.public.routes import public_bp
    from app.modules.users.routes import users_bp

    for bp in (
        public_bp,
        auth_bp,
        users_bp,
        property_bp,
        audit_bp,
        notifications_bp,
        notices_bp,
        complaints_bp,
        facilities_bp,
        payments_bp,
        contact_bp,
        files_bp,
        analytics_bp,
    ):
        app.register_blueprint(bp)


def create_app(config_name: str | None = None) -> Flask:
    env = config_name or os.environ.get("FLASK_ENV", "development")
    config_cls = CONFIG_MAP.get(env, CONFIG_MAP["development"])

    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_cls)

    db.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)

    _import_models()
    register_error_handlers(app)
    _register_blueprints(app)
    register_cli_commands(app)

    @app.before_request
    def _before_request():
        g.request_id = str(uuid.uuid4())
        load_current_session()
        validate_csrf()

    @app.after_request
    def _after_request(response):
        response.headers.setdefault("X-Request-ID", getattr(g, "request_id", ""))
        return apply_security_headers(response)

    # Same-site SPA static serving for production (Render single Web Service)
    dist_dir = Path(app.config["FRONTEND_DIST_DIR"])

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def serve_spa(path: str):
        if path.startswith("api/"):
            return error_response("API endpoint not found.", "NOT_FOUND", 404)
        if dist_dir.is_dir():
            target = (dist_dir / path).resolve()
            if path and str(target).startswith(str(dist_dir.resolve())) and target.is_file():
                return send_from_directory(dist_dir, path)
            index_file = dist_dir / "index.html"
            if index_file.is_file():
                return send_from_directory(dist_dir, "index.html")
        return error_response(
            "Frontend build not found. Run Vite dev server locally or build frontend/dist.",
            "FRONTEND_NOT_BUILT",
            404,
        )

    # Ensure empty package init safety & start scheduler if enabled
    if app.config.get("RUN_SCHEDULER") and not app.config.get("TESTING"):
        init_scheduler(app)

    return app
