swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "Security Compliance API",
        "description": "CIS Benchmark Automation API",
        "version": "1.0.0"
    },
    "securityDefinitions": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "JWT Authorization header using Bearer scheme. Example: Bearer <token>"
        }
    }
}