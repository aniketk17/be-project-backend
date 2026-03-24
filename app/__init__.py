from flask import Flask
from flask_cors import CORS
from flasgger import Swagger
from app.core.swagger_config import swagger_template
from app.core.logging_config import setup_logging
from app.routes.api_routes import api_bp
from app.routes.auth_routes import auth_bp
from app.routes.vm_routes import vm_bp          # ← ADD THIS

def create_app() -> Flask:

    app = Flask(__name__)

    CORS(app)

    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(vm_bp)               # ← ADD THIS

    setup_logging()

    Swagger(app, template=swagger_template)

    return app