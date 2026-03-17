import logging

from app.core.llm import ask_llm, parser
from app.utils.prompts.prompt_builder import get_search_api_prompts


logger = logging.getLogger(__name__)


class QueryService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service
        logger.info("QueryService initialized")

    def query(self, document_id, message):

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

            completion = ask_llm(prompt)

            logger.debug("Parsing LLM response")

            result = parser.parse(completion)

            logger.info(
                "Query completed successfully | document_id=%s",
                document_id
            )

            return result.model_dump()

        except Exception:

            logger.exception(
                "Query processing failed | document_id=%s",
                document_id
            )

            raise