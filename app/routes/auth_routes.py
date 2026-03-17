from flask import Blueprint, request, jsonify
from app.services.auth_service import AuthService

auth_bp = Blueprint("auth", __name__)

auth_service = AuthService()


# ---------------- REGISTER ---------------- #

@auth_bp.route("/auth/register", methods=["POST"])
def register():
    """
    Register a new user
    ---
    tags:
      - Authentication
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
            - password
          properties:
            username:
              type: string
              example: aniket
            email:
              type: string
              example: aniket@test.com
            password:
              type: string
              example: strongpassword123
    responses:
      200:
        description: User registered successfully
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            user_id:
              type: string
              example: 65f4c8a12a5d2c1f9a9a8b7a
      400:
        description: Validation error
    """

    data = request.get_json()

    if not data or "email" not in data or "password" not in data:
        return jsonify({"error": "email and password required"}), 400

    try:

        user_id = auth_service.register(
            data.get("username"),
            data["email"],
            data["password"]
        )

        return jsonify({
            "status": "success",
            "user_id": user_id
        })

    except ValueError as exc:

        return jsonify({"error": str(exc)}), 400


# ---------------- LOGIN ---------------- #

@auth_bp.route("/auth/login", methods=["POST"])
def login():
    """
    Login user and return JWT token
    ---
    tags:
      - Authentication
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
            - password
          properties:
            email:
              type: string
              example: aniket@test.com
            password:
              type: string
              example: strongpassword123
    responses:
      200:
        description: Login successful
        schema:
          type: object
          properties:
            token:
              type: string
              example: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
      401:
        description: Invalid credentials
    """

    data = request.get_json()

    if not data or "email" not in data or "password" not in data:
        return jsonify({"error": "email and password required"}), 400

    try:

        token = auth_service.login(
            data["email"],
            data["password"]
        )

        return jsonify({
            "token": token
        })

    except ValueError as exc:

        return jsonify({"error": str(exc)}), 401