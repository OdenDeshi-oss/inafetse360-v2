"""
Aplicación principal Flask.
Módulo 1 - Autorregistro de Postulante.
v5 - Con catálogos CRUD y documentos DJ
"""
import os
from flask import Flask
from flask_cors import CORS
from config import Config
from db import db
from services.admin_schema import ensure_admin_schema
from services.form_access_schema import ensure_form_access_schema


def create_app():
    """Factory de la aplicación Flask."""
    app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Inicializar extensiones
    db.init_app(app)
    CORS(app, origins=Config.CORS_ORIGINS, supports_credentials=True)

    with app.app_context():
        ensure_admin_schema()
        ensure_form_access_schema()

    # Registrar blueprints
    from routes.postulantes import postulantes_bp
    from routes.catalogos import catalogos_bp
    from routes.documentos import documentos_bp
    from routes.fotos import fotos_bp
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.accesos import accesos_bp

    app.register_blueprint(postulantes_bp)
    app.register_blueprint(catalogos_bp)
    app.register_blueprint(documentos_bp)
    app.register_blueprint(fotos_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(accesos_bp)

    # Health check
    @app.route("/api/health", methods=["GET"])
    def health():
        return {"status": "ok", "modulo": "autorregistro", "version": "v5"}, 200

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        if not app.debug:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=Config.DEBUG)
