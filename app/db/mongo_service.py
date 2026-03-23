from pymongo import MongoClient
from dotenv import load_dotenv
import os
from datetime import datetime
from app.core.config import MONGO_URI, MONGO_DB

class MongoService:

    _instance = None

    def __new__(cls):

        if cls._instance is None:

            cls._instance = super(MongoService, cls).__new__(cls)

            mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
            db_name = os.getenv("MONGO_DB", "vm_scanner")

            client = MongoClient(mongo_uri)

            cls._instance.client = client
            cls._instance.db = client[db_name]

            # Collections
            cls._instance.users = cls._instance.db["users"]
            cls._instance.documents = cls._instance.db["documents"]
            cls._instance.headings = cls._instance.db["headings"]
            cls._instance.scripts = cls._instance.db["scripts"]

        return cls._instance
    