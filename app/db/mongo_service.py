from pymongo import MongoClient
from dotenv import load_dotenv
import os
from datetime import datetime


class MongoService:

    _instance = None

    def __new__(cls):

        if cls._instance is None:

            cls._instance = super(MongoService, cls).__new__(cls)

            mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
            db_name = os.getenv("DB_NAME", "vm_scanner")

            client = MongoClient(mongo_uri)

            cls._instance.client = client
            cls._instance.db = client[db_name]

            # Collections
            cls._instance.users = cls._instance.db["users"]
            cls._instance.documents = cls._instance.db["documents"]
            cls._instance.headings = cls._instance.db["headings"]
            cls._instance.scripts = cls._instance.db["scripts"]

            cls._instance._create_indexes()

        return cls._instance
    # ---------- Indexes ----------

    def _create_indexes(self):

        self.users.create_index("email", unique=True)
        self.users.create_index("username", unique=True)

        self.scripts.create_index("control_id")
        self.scripts.create_index("document_id")
        self.scripts.create_index("created_by")

    # ---------- USER COLLECTION ----------

    def create_user(self, username, email, password_hash):

        user = {
            "username": username,
            "email": email,
            "password_hash": password_hash,
            "created_at": datetime.utcnow()
        }

        return self.users.insert_one(user)

    def get_user_by_email(self, email):

        return self.users.find_one({"email": email})

    def get_user(self, user_id):

        return self.users.find_one({"_id": user_id})

    # ---------- SCRIPT COLLECTION ----------

    def create_script(self, script_data):

        script = {
            "control_id": script_data["control_id"],
            "document_id": script_data["document_id"],
            "document_gcp_path": script_data["document_gcp_path"],
            "title": script_data["title"],
            "description": script_data["description"],
            "impact": script_data["impact"],
            "audit_script": script_data["audit_script"],
            "remediation_script": script_data["remediation_script"],
            "created_by": script_data["created_by"],
            "created_at": datetime.utcnow()
        }

        return self.scripts.insert_one(script)

    def get_scripts_by_document(self, document_id):

        return list(self.scripts.find({"document_id": document_id}))

    def get_script(self, control_id):

        return self.scripts.find_one({"control_id": control_id})

    def update_script(self, control_id, update_data):

        return self.scripts.update_one(
            {"control_id": control_id},
            {"$set": update_data}
        )

    def delete_script(self, control_id):

        return self.scripts.delete_one({"control_id": control_id})
    
    # ---------Document Collection--------

    def create_document(self, title, version, file_name, local_path, user_id):

        doc = {
            "title": title,
            "version": version,
            "file_name": file_name,
            "local_path": local_path,
            "uploaded_by": user_id,
            "uploaded_at": datetime.utcnow()
        }

        return self.documents.insert_one(doc)

    def get_document(self, document_id):

        return self.documents.find_one({"_id": document_id})

    def get_documents_by_user(self, user_id):

        return list(self.documents.find({"uploaded_by": user_id}))