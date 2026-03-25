from enum import Enum

class LLMProvider(str, Enum):
    HUGGINGFACE = "huggingface"
    GEMINI = "gemini"
    MISTRAL = "mistral"


class HuggingFaceModel(str, Enum):
    LLAMA3_8B_INSTRUCT = "meta-llama/Meta-Llama-3-8B-Instruct"
    MIXTRAL_8X7B = "mistralai/Mixtral-8x7B-Instruct-v0.1"
    ZEPHYR_7B = "HuggingFaceH4/zephyr-7b-beta"


class GeminiModel(str, Enum):
    GEMINI_FLASH = "gemini-2.0-flash"
    GEMINI_PRO = "gemini-1.5-pro"


class MistralModel(str, Enum):
    MISTRAL_SMALL = "mistral-small-latest"
    MISTRAL_MEDIUM = "mistral-medium-latest"
    MISTRAL_LARGE = "mistral-large-latest"


DEFAULT_MODELS = {
    LLMProvider.HUGGINGFACE: HuggingFaceModel.LLAMA3_8B_INSTRUCT,
    LLMProvider.GEMINI: GeminiModel.GEMINI_FLASH,
    LLMProvider.MISTRAL: MistralModel.MISTRAL_SMALL,
}