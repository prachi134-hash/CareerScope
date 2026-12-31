import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()


def create_app():
    from app.services.limits import validate_security_config

    validate_security_config()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

    # Trust only the configured number of proxies.
    hops = int(os.getenv("PROXY_HOPS", "0"))
    if hops:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops)

    origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
    CORS(app, resources={r"/api/*": {"origins": origins}})

    from app.routes.market import bp as market_bp
    from app.routes.resume import bp as resume_bp

    app.register_blueprint(market_bp)
    app.register_blueprint(resume_bp)

    @app.get("/api/health")
    def health():
        from app.db import fetch_all

        try:
            fetch_all("SELECT 1")
            return jsonify(status="ok", database="connected"), 200
        except Exception:
            app.logger.exception("Health check database connection failed")
            return jsonify(status="error", database="unavailable"), 503

    for code in (400, 404, 405, 413, 422, 429):
        app.register_error_handler(
            code, lambda e: (jsonify(error=e.description), e.code)
        )

    @app.errorhandler(500)
    def internal_server_error(e):
        app.logger.error("Internal server error: %s", e.original_exception)
        return jsonify(error="An internal server error occurred."), 500


    if os.getenv("WARM_UP") == "1":
        import threading
        from app.services import matcher

        def _warm_up():
            try:
                matcher.warm_up()
                app.logger.info("CareerScope matcher warm-up completed.")
            except Exception:
                app.logger.exception("Matcher warm-up failed; first requests may be slower.")

        threading.Thread(
            target=_warm_up,
            name="careerscope-warmup",
            daemon=True,
        ).start()

    return app