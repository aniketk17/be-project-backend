from flask import Flask
from flask_cors import CORS
from flasgger import Swagger

from app.routes.routes import api_bp


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app)

    # Register blueprints
    app.register_blueprint(api_bp)

    # Initialize Swagger UI (defaults to /apidocs)
    Swagger(app)

    return app