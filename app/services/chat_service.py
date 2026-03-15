from app.core.llm import ask_llm
from app.utils.prompts.prompt_builder import get_chat_service_prompt

class ChatService:

    def __init__(self, retrieval_service):
        self.retrieval_service = retrieval_service

    def chat(self, os_version, message):

        model_context = self.retrieval_service.retrieve_context(
            os_version,
            message,
            top_k=5
        )

        prompt = get_chat_service_prompt(os_version=os_version,message=message,model_context=model_context)
        return ask_llm(prompt)