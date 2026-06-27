import os
from enum import Enum
from typing import Union
from .llm_models import *
from app.core.config import (
    HF_API_KEY, GEMINI_API_KEY, MISTRAL_API_KEY,
    OPENAI_API_KEY, ANTHROPIC_API_KEY,
)
try:
    from mistralai import Mistral
except ImportError:
    from mistralai.client import Mistral


class LLMClient:
    """
    Unified LLM client supporting HuggingFace, Gemini, Mistral, OpenAI, and Anthropic.

    User only passes the model. Provider and API key are resolved automatically.

    Example:

        client = LLMClient(model=GeminiModel.GEMINI_FLASH)
        response = client.ask("What is the capital of France?")

        client = LLMClient(model=OpenAIModel.GPT_4O_MINI)
        response = client.ask("Explain SSH hardening.")

        client = LLMClient(model=AnthropicModel.CLAUDE_35_HAIKU)
        response = client.ask("Explain CIS controls.")

        # Or pass raw model-id string:
        client = LLMClient(model="gpt-4o")
    """

    def __init__(
        self,
        model: Union[str, Enum],
        max_tokens: int = 700,
        temperature: float = 0.2,
        top_p: float = 0.9,
    ):

        if isinstance(model, Enum):
            self.model = model.value
            self.provider = self._infer_provider(model)
        else:
            self.model = model
            self.provider = self._infer_provider_from_string(model)

        self.max_tokens = max_tokens
        self.temperature = temperature
        self.top_p = top_p

        self.api_key = self._load_api_key()

        self._client = self._init_client()

    def _infer_provider(self, model_enum: Enum) -> LLMProvider:

        if isinstance(model_enum, HuggingFaceModel):
            return LLMProvider.HUGGINGFACE

        if isinstance(model_enum, GeminiModel):
            return LLMProvider.GEMINI

        if isinstance(model_enum, MistralModel):
            return LLMProvider.MISTRAL

        if isinstance(model_enum, OpenAIModel):
            return LLMProvider.OPENAI

        if isinstance(model_enum, AnthropicModel):
            return LLMProvider.ANTHROPIC

        raise ValueError("Unsupported model enum")

    def _infer_provider_from_string(self, model: str) -> LLMProvider:

        m = model.lower()

        if "gemini" in m:
            return LLMProvider.GEMINI

        if "mistral" in m or "mixtral" in m:
            return LLMProvider.MISTRAL

        if "gpt" in m or "o1" in m or "o3" in m:
            return LLMProvider.OPENAI

        if "claude" in m:
            return LLMProvider.ANTHROPIC

        return LLMProvider.HUGGINGFACE

    def _load_api_key(self) -> str:

        env_map = {
            LLMProvider.HUGGINGFACE: HF_API_KEY,
            LLMProvider.GEMINI: GEMINI_API_KEY,
            LLMProvider.MISTRAL: MISTRAL_API_KEY,
            LLMProvider.OPENAI: OPENAI_API_KEY,
            LLMProvider.ANTHROPIC: ANTHROPIC_API_KEY,
        }

        api_key = env_map[self.provider]

        if not api_key:
            raise ValueError(f"{self.provider.value.upper()} API key not set")

        return api_key

    def _init_client(self):

        if self.provider == LLMProvider.HUGGINGFACE:
            from openai import OpenAI

            return OpenAI(
                base_url="https://router.huggingface.co/v1",
                api_key=self.api_key,
            )

        elif self.provider == LLMProvider.GEMINI:
            from google import genai

            return genai.Client(api_key=self.api_key)

        elif self.provider == LLMProvider.MISTRAL:

            return Mistral(api_key=self.api_key)

        elif self.provider == LLMProvider.OPENAI:
            from openai import OpenAI

            return OpenAI(api_key=self.api_key)

        elif self.provider == LLMProvider.ANTHROPIC:
            import anthropic

            return anthropic.Anthropic(api_key=self.api_key)

        raise ValueError(f"Unsupported provider: {self.provider}")

    def ask(self, prompt: str) -> str:

        if self.provider == LLMProvider.HUGGINGFACE:
            return self._ask_huggingface(prompt)

        elif self.provider == LLMProvider.GEMINI:
            return self._ask_gemini(prompt)

        elif self.provider == LLMProvider.MISTRAL:
            return self._ask_mistral(prompt)

        elif self.provider == LLMProvider.OPENAI:
            return self._ask_openai(prompt)

        elif self.provider == LLMProvider.ANTHROPIC:
            return self._ask_anthropic(prompt)

        raise ValueError(f"Unsupported provider: {self.provider}")

    def _ask_huggingface(self, prompt: str) -> str:

        completion = self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            top_p=self.top_p,
        )

        return completion.choices[0].message.content

    def _ask_gemini(self, prompt: str) -> str:

        from google.genai import types

        response = self._client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=self.max_tokens,
                temperature=self.temperature,
                top_p=self.top_p,
            ),
        )

        return response.text

    def _ask_mistral(self, prompt: str) -> str:

        response = self._client.chat.complete(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            top_p=self.top_p,
        )

        return response.choices[0].message.content

    def _ask_openai(self, prompt: str) -> str:

        completion = self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            top_p=self.top_p,
        )

        return completion.choices[0].message.content

    def _ask_anthropic(self, prompt: str) -> str:

        message = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )

        return message.content[0].text

    def __repr__(self):

        return f"LLMClient(provider={self.provider}, model={self.model})"