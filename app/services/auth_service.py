import jwt
import datetime
import os
from dotenv import load_dotenv
from flask_bcrypt import Bcrypt
from app.db.mongo_service import MongoService

load_dotenv()

bcrypt = Bcrypt()
mongo = MongoService()


class AuthService:

    def register(self, username, email, password):

        existing_user = mongo.users.find_one({"email": email})

        if existing_user:
            raise ValueError("User already exists")

        password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

        user = {
            "username": username,
            "email": email,
            "password": password_hash,
            "created_at": datetime.datetime.utcnow()
        }

        result = mongo.users.insert_one(user)

        return str(result.inserted_id)

    def login(self, email, password):

        user = mongo.users.find_one({"email": email})

        if not user:
            raise ValueError("Invalid credentials")

        if not bcrypt.check_password_hash(user["password"], password):
            raise ValueError("Invalid credentials")

        payload = {
            "user_id": str(user["_id"]),
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=12)
        }

        token = jwt.encode(
            payload,
            os.getenv("JWT_SECRET"),
            algorithm="HS256"
        )

        # ensure string
        if isinstance(token, bytes):
            token = token.decode("utf-8")

        return token