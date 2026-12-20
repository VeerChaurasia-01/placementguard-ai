"""PlacementGuard AI — Flask REST API & Production Static Server."""

import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from config import settings
from backend.routes.dashboard import dashboard_bp
from backend.routes.documents import documents_bp
from backend.routes.eligibility import eligibility_bp
from backend.routes.health import health_bp


FRONTEND_DIST = settings.BASE_DIR / "frontend" / "dist"


def create_app() -> Flask:
    app = Flask(
        __name__,
        static_folder=str(FRONTEND_DIST) if FRONTEND_DIST.exists() else None,
        static_url_path="",
    )

    # Max upload size enforced at Flask level (+2 MB buffer for multipart headers)
    app.config["MAX_CONTENT_LENGTH"] = settings.MAX_UPLOAD_BYTES + 2 * 1024 * 1024

    # Enable CORS for local Vite dev server or custom origin
    cors_origins = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    CORS(app, resources={r"/api/*": {"origins": [o.strip() for o in cors_origins if o.strip()]}})

    # Register API blueprints
    app.register_blueprint(health_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(eligibility_bp)

    @app.errorhandler(413)
    def handle_too_large(_err):
        return (
            jsonify({"error": f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB."}),
            413,
        )

    @app.errorhandler(404)
    def handle_not_found(err):
        if request.path.startswith("/api/") or not FRONTEND_DIST.exists():
            return jsonify({"error": "Endpoint not found."}), 404
        return send_from_directory(str(FRONTEND_DIST), "index.html")

    # Serve built React SPA for all non-API routes in production
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_spa(path: str):
        if path.startswith("api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        if FRONTEND_DIST.exists():
            target = FRONTEND_DIST / path
            if path and target.exists() and target.is_file():
                return send_from_directory(str(FRONTEND_DIST), path)
            return send_from_directory(str(FRONTEND_DIST), "index.html")
        return jsonify(
            {
                "service": "PlacementGuard AI Backend API",
                "status": "running",
                "note": "Frontend build not found. Run `npm run build` in frontend/ or start Vite dev server.",
            }
        )

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
