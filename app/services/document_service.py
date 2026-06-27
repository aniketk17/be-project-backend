import logging
from app.db.mongo_service import MongoService

logger = logging.getLogger(__name__)


class DocumentService:

    def __init__(self):
        self.mongo = MongoService()

    def get_user_documents(self, user_id: str):

        logger.info("Fetching documents | user_id=%s", user_id)

        documents = list(
            self.mongo.documents.find(
                {"uploaded_by": user_id},
                {"file_name": 1, "uploaded_at": 1, "status": 1}
            )
        )

        results = []

        for doc in documents:
            results.append({
                "document_id": str(doc["_id"]),
                "file_name": doc["file_name"],
                "uploaded_at": doc["uploaded_at"],
                "status": doc.get("status", "ready")  # legacy docs default to ready
            })

        return results

    # ------------------------------------------------
    # Get headings with pagination
    # ------------------------------------------------

    def get_document_headings(self, document_id: str, page: int, page_size: int):

        logger.info(
            "Fetching headings | document_id=%s page=%s page_size=%s",
            document_id,
            page,
            page_size
        )

        skip = (page - 1) * page_size

        cursor = self.mongo.headings.find(
            {"document_id": document_id}
        ).skip(skip).limit(page_size)

        total = self.mongo.headings.count_documents({
            "document_id": document_id
        })

        headings = []

        for item in cursor:
            headings.append({
                "heading_id": str(item["_id"]),
                "title": item["title"],
                "created_at": item.get("created_at")
            })

        return {
            "headings": headings,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    
    def get_document_scripts(self, document_id: str, page: int, page_size: int):

        logger.info(
            "Fetching scripts | document_id=%s page=%s page_size=%s",
            document_id,
            page,
            page_size
        )

        skip = (page - 1) * page_size

        cursor = self.mongo.scripts.find(
            {"document_id": document_id}
        ).skip(skip).limit(page_size)

        total = self.mongo.scripts.count_documents({
            "document_id": document_id
        })

        scripts = []

        for item in cursor:
            scripts.append({
                "script_id": str(item["_id"]),
                "heading_id": item.get("heading_id"),
                "title": item.get("title"),
                "audit": item.get("audit"),
                "remediation": item.get("remediation"),
                "created_at": item.get("created_at")
            })

        logger.info(
            "Scripts fetched | document_id=%s count=%s",
            document_id,
            len(scripts)
        )

        return {
            "scripts": scripts,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    

    def get_all_document_scripts(self, document_id: str):
        """Fetch all scripts for a document without pagination"""
        logger.info("Fetching all scripts | document_id=%s", document_id)

        cursor = self.mongo.scripts.find({"document_id": document_id})

        scripts = []
        for item in cursor:
            scripts.append({
                "script_id":   str(item["_id"]),
                "heading_id":  item.get("heading_id"),
                "title":       item.get("title"),
                "audit":       item.get("audit"),
                "remediation": item.get("remediation"),
                "created_at":  item.get("created_at")
            })

        logger.info("All scripts fetched | document_id=%s count=%s", document_id, len(scripts))
        return scripts