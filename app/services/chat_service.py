from app.core.llm_config.llm_client import LLMClient
from app.core.llm_config.llm_models import HuggingFaceModel
from app.utils.prompts.prompt_builder import get_chat_service_prompt

_default_llm = LLMClient(model=HuggingFaceModel.LLAMA3_8B_INSTRUCT)

class ChatService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service

    def chat(self, document_id, message, llm_model=None):
        """
        Chat with document context.

        Args:
            document_id: ID of the document to retrieve context from.
            message: User message / question.
            llm_model: Optional LLMClient instance. Falls back to the default
                       HuggingFace LLaMA model when not provided.
        """
        model = llm_model or _default_llm

        model_context = self.retrieval_service.retrieve_context(
            document_id,
            message,
            top_k=5
        )

        prompt = get_chat_service_prompt(
            message=message,
            model_context=model_context or ""
        )

        return model.ask(prompt)