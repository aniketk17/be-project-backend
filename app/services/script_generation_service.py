import logging
import threading
import time
import os
import re, json
from app.core.utils import parser, extract_json
from app.utils.prompts.prompt_builder import get_search_api_prompts
from app.db.mongo_service import MongoService
from app.services.script_sanitizer_service import ScriptSanitizer
from app.core.llm_config.llm_client import *
from app.core.llm_config.llm_models import *
from json_repair import repair_json
import json

logger = logging.getLogger(__name__)
sanitizer = ScriptSanitizer()
llm_model = LLMClient(model=MistralModel.MISTRAL_MEDIUM)

class ScriptGenerationService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service
        self.mongo = MongoService()

        self.llm_delay = float(os.getenv("LLM_CALL_DELAY", 1.5))

    def generate_scripts_for_document(self, document_id):

        logger.info("Script generation started | document_id=%s", document_id)

        headings = list(self.mongo.headings.find({
            "document_id": document_id
        }))

        logger.info("Total headings found | count=%s", len(headings))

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

                completion = llm_model.ask(prompt)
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

            # delay between LLM calls
            time.sleep(self.llm_delay)

        logger.info(
            "Script generation completed | document_id=%s",
            document_id
        )

    def start_background_generation(self, document_id):

        thread = threading.Thread(
            target=self.generate_scripts_for_document,
            args=(document_id,),
            daemon=True
        )

        thread.start()

