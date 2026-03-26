from app.core.llm_config.llm_client import *
from app.core.llm_config.llm_models import *
from app.utils.prompts.prompt_builder import get_chat_service_prompt

llm_model = LLMClient(model=HuggingFaceModel.LLAMA3_8B_INSTRUCT)

class ChatService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service

    def chat(self, document_id, message):

        model_context = self.retrieval_service.retrieve_context(
            document_id,
            message,
            top_k=5
        )

        prompt = get_chat_service_prompt(
            message=message,
            model_context=model_context or ""
        )

        return llm_model.ask(prompt)