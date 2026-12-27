import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()


def create_app():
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
        return jsonify(status="ok")

    for code in (400, 404, 405, 413, 422, 429, 500):
        app.register_error_handler(code, lambda e: (jsonify(error=e.description), e.code))

    return app