import logging

from app.core.utils import parser, extract_json
from app.utils.prompts.prompt_builder import get_search_api_prompts
from app.core.llm_config.llm_client import LLMClient
from app.core.llm_config.llm_models import MistralModel
from app.services.script_sanitizer_service import ScriptSanitizer

logger = logging.getLogger(__name__)
sanitizer = ScriptSanitizer()
_default_llm = LLMClient(model=MistralModel.MISTRAL_MEDIUM)

class QueryService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service
        logger.info("QueryService initialized")

    def query(self, document_id, message, llm_model=None):
        """
        Query a CIS control and generate audit/remediation scripts.

        Args:
            document_id: ID of the document to retrieve context from.
            message: The control or query string.
            llm_model: Optional LLMClient instance. Falls back to the default
                       Mistral Medium model when not provided.
        """
        model = llm_model or _default_llm

        logger.info(
            "Query started | document_id=%s",
            document_id
        )

        try:

            logger.debug("Retrieving context from vector database")

            model_context = self.retrieval_service.retrieve_context(
                document_id,
                message,
                top_k=10
            )

            logger.debug(
                "Context retrieved | document_id=%s context_length=%s",
                document_id,
                len(model_context)
            )

            logger.debug("Generating prompt for LLM")

            prompt = get_search_api_prompts(
                message=message,
                model_context=model_context
            )

            logger.info("Sending request to LLM")

            completion = model.ask(prompt)

            logger.debug("Parsing LLM response")

            completion = extract_json(completion)
            result = parser.parse(completion)
            sanitize_results = sanitizer.sanitize_from_search_response(result.model_dump())

            logger.info(
                "Query completed successfully | document_id=%s",
                document_id
            )

            return sanitize_results

        except Exception:

            logger.exception(
                "Query processing failed | document_id=%s",
                document_id
            )

            raise