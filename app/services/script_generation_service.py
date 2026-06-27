import logging
import threading
import time
import os
import re, json
from app.core.utils import parser, extract_json
from app.utils.prompts.prompt_builder import get_search_api_prompts
from app.db.mongo_service import MongoService
from app.services.script_sanitizer_service import ScriptSanitizer
from app.core.llm_config.llm_client import LLMClient
from app.core.llm_config.llm_models import MistralModel
from json_repair import repair_json
import json

logger = logging.getLogger(__name__)
sanitizer = ScriptSanitizer()
_default_llm = LLMClient(model=MistralModel.MISTRAL_MEDIUM)

class ScriptGenerationService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service
        self.mongo = MongoService()

        self.llm_delay = float(os.getenv("LLM_CALL_DELAY", 1.5))

    def generate_scripts_for_document(self, document_id, model: str = None):
        """
        Generate audit/remediation scripts for every heading in a document.

        Args:
            document_id: The document to process.
            model: Optional raw model ID string (e.g. "gpt-4o-mini").
                   Falls back to the default Mistral Medium when not provided.
        """
        llm = LLMClient(model=model) if model else _default_llm

        logger.info(
            "Script generation started | document_id=%s model=%s",
            document_id,
            llm.model,
        )

        headings = list(self.mongo.headings.find({
            "document_id": document_id
        }))

        logger.info("Total headings found | count=%s", len(headings))
        
        task_key = f"gen_scripts_{document_id}"
        self.mongo.task_controls.update_one(
            {"_id": task_key},
            {"$set": {"cancel_requested": False}},
            upsert=True
        )

        for i, heading in enumerate(headings):

            heading_id = str(heading["_id"])
            title = heading["title"]

            try:

                # ------------------------------------------------
                # Skip if script already exists
                # ------------------------------------------------
                existing_script = self.mongo.scripts.find_one({
                    "document_id": document_id,
                    "heading_id": heading_id
                })

                if existing_script:

                    logger.info(
                        "Skipping existing script | title=%s",
                        title
                    )

                    continue

                logger.info(
                    "Generating script | %s/%s | title=%s",
                    i + 1,
                    len(headings),
                    title
                )

                context = self.retrieval_service.retrieve_context(
                    document_id,
                    title,
                    top_k=10
                )

                prompt = get_search_api_prompts(
                    message=title,
                    model_context=context
                )

                completion = llm.ask(prompt)
                completion = extract_json(completion)
                data = repair_json(completion)
                result = parser.parse(data)
                sanitize_result = sanitizer.sanitize_from_search_response(result.model_dump())

                self.mongo.scripts.insert_one({
                    "document_id": document_id,
                    "heading_id": heading_id,
                    "title": title,
                    "audit": sanitize_result["audit"],
                    "remediation": sanitize_result["remediation"],
                    "created_at": time.time()
                })

                logger.info("Script stored | title=%s", title)

            except Exception:

                logger.exception(
                    "Script generation failed | title=%s",
                    title
                )

            # Check for cancellation before sleeping and continuing
            ctrl = self.mongo.task_controls.find_one({"_id": task_key})
            if ctrl and ctrl.get("cancel_requested"):
                logger.warning("Script generation cancelled by user | document_id=%s", document_id)
                break

            # delay between LLM calls
            time.sleep(self.llm_delay)

        logger.info(
            "Script generation completed | document_id=%s",
            document_id
        )

    def start_background_generation(self, document_id, model: str = None):
        """
        Kick off script generation in a daemon thread.

        Args:
            document_id: The document to process.
            model: Optional raw model ID string forwarded to generate_scripts_for_document.
        """
        thread = threading.Thread(
            target=self.generate_scripts_for_document,
            args=(document_id, model),
            daemon=True
        )

        thread.start()
