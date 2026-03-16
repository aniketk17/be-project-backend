from app.core.llm import ask_llm, parser, extract_json_from_llm_response
from app.utils.prompts.prompt_builder import get_search_api_prompts

class QueryService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service

    def query(self, user_id, message):

        model_context = self.retrieval_service.retrieve_context(
            user_id,
            message,
            top_k=10
        )

        prompt = get_search_api_prompts(message=message,model_context=model_context)
        completion = ask_llm(prompt)
        result = parser.parse(completion)

        return result.model_dump()