from flask import Flask
from flask_cors import CORS
from flasgger import Swagger
from app.core.swagger_config import swagger_template
from app.core.logging_config import setup_logging
from app.core.websocket import sock
from app.routes.api_routes import api_bp
from app.routes.auth_routes import auth_bp
from app.routes.vm_routes import vm_bp
from app.routes.schedule_routes import schedule_bp

def create_app() -> Flask:

    app = Flask(__name__)

    # Set WebSocket options (50MB maximum message size for large PDFs)
    app.config['SOCK_SERVER_OPTIONS'] = {'max_message_size': 50 * 1024 * 1024}

    # Allow all domains, all methods, and all headers
    CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=False)

    sock.init_app(app)

    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(vm_bp)
    app.register_blueprint(schedule_bp)

    @app.after_request
    def add_pna_headers(response):
        # Allow public websites (Vercel) to access localhost by opting into Private Network Access
        response.headers['Access-Control-Allow-Private-Network'] = 'true'
        return response

    setup_logging()

    Swagger(app, template=swagger_template)

    # Start APScheduler (loads all enabled schedules from MongoDB)
    from app.services.scheduler_service import SchedulerService
    SchedulerService().start()

    return app