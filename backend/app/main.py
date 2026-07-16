from flask import Flask
from flask_cors import CORS

from app.database import init_db
from app.routes.predict_routes import predict_bp
from app.routes.account_routes import account_bp
from app.routes.model_routes import model_bp
from app.config import CORS_ORIGINS


def create_app():
    app = Flask(__name__)
    CORS(app, origins=CORS_ORIGINS)

    # Initialize database (creates table if it doesn't exist)
    init_db()

    # Register routes
    app.register_blueprint(predict_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(model_bp)

    @app.route("/")
    def health_check():
        return {"status": "Fake Account Detector API is running"}

    return app
