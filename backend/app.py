from flask import Flask, jsonify, render_template, send_from_directory
from flask_cors import CORS

from backend.connections.elasticsearch_client import (
    check_elasticsearch_connection
)

from backend.routes.transaction_routes import transaction_bp
from backend.routes.log_routes import log_bp
from backend.routes.upload_routes import upload_bp
from flask_swagger_ui import get_swaggerui_blueprint
from backend.routes.search_routes import search_bp
from backend.routes.anomaly_routes import anomaly_bp
from backend.routes.alert_routes import alert_bp

def create_app():
    app = Flask(
        __name__,
        template_folder="../frontend/templates",
        static_folder="../frontend/static",
        static_url_path="/static"
    )
    SWAGGER_URL = "/docs"

    swagger_bp = get_swaggerui_blueprint(
        SWAGGER_URL,
        "/swagger.yaml",
        config={
            "app_name": "E-Commerce Monitoring API"
        }
    )

    app.register_blueprint(swagger_bp, url_prefix=SWAGGER_URL)

    CORS(app)

    # Enregistrement des routes
    app.register_blueprint(
        transaction_bp,
        url_prefix="/api/transactions"
    )

    app.register_blueprint(
        log_bp,
        url_prefix="/api/logs"
    )

    app.register_blueprint(
        upload_bp,
        url_prefix="/api/upload"
    )

    app.register_blueprint(
        search_bp,
        url_prefix="/api/search"
    )

    app.register_blueprint(
        anomaly_bp,
        url_prefix="/api/anomalies"
    )

    app.register_blueprint(
        alert_bp,
        url_prefix="/api/alerts"
    )


    @app.route("/", methods=["GET"])
    def home():
        return render_template("dashboard.html")

    @app.route("/api/health", methods=["GET"])
    def health():
        connection = check_elasticsearch_connection()

        status_code = 200 if connection["connected"] else 503

        return jsonify({
            "success": connection["connected"],
            "elasticsearch": connection
        }), status_code

    @app.route("/swagger.yaml")
    def swagger_spec():
        return send_from_directory("static", "swagger.yaml")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5002,
        debug=True
    )
