from enum import Enum


class LLMProvider(str, Enum):
    HUGGINGFACE = "huggingface"
    GEMINI = "gemini"
    MISTRAL = "mistral"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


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


class OpenAIModel(str, Enum):
    GPT_4O = "gpt-4o"
    GPT_4O_MINI = "gpt-4o-mini"
    GPT_4_TURBO = "gpt-4-turbo"
    GPT_35_TURBO = "gpt-3.5-turbo"


class AnthropicModel(str, Enum):
    CLAUDE_35_SONNET = "claude-3-5-sonnet-20241022"
    CLAUDE_35_HAIKU = "claude-3-5-haiku-20241022"
    CLAUDE_3_OPUS = "claude-3-opus-20240229"


DEFAULT_MODELS = {
    LLMProvider.HUGGINGFACE: HuggingFaceModel.LLAMA3_8B_INSTRUCT,
    LLMProvider.GEMINI: GeminiModel.GEMINI_FLASH,
    LLMProvider.MISTRAL: MistralModel.MISTRAL_SMALL,
    LLMProvider.OPENAI: OpenAIModel.GPT_4O_MINI,
    LLMProvider.ANTHROPIC: AnthropicModel.CLAUDE_35_HAIKU,
}

# ─────────────────────────────────────────────────────────
# Human-readable catalogue used by the /models API endpoint
# ─────────────────────────────────────────────────────────
MODEL_CATALOGUE = [
    {
        "provider": LLMProvider.OPENAI,
        "provider_label": "OpenAI",
        "models": [
            {"id": OpenAIModel.GPT_4O, "label": "GPT-4o"},
            {"id": OpenAIModel.GPT_4O_MINI, "label": "GPT-4o Mini"},
            {"id": OpenAIModel.GPT_4_TURBO, "label": "GPT-4 Turbo"},
            {"id": OpenAIModel.GPT_35_TURBO, "label": "GPT-3.5 Turbo"},
        ],
    },
    {
        "provider": LLMProvider.ANTHROPIC,
        "provider_label": "Anthropic",
        "models": [
            {"id": AnthropicModel.CLAUDE_35_SONNET, "label": "Claude 3.5 Sonnet"},
            {"id": AnthropicModel.CLAUDE_35_HAIKU, "label": "Claude 3.5 Haiku"},
            {"id": AnthropicModel.CLAUDE_3_OPUS, "label": "Claude 3 Opus"},
        ],
    },
    {
        "provider": LLMProvider.GEMINI,
        "provider_label": "Google Gemini",
        "models": [
            {"id": GeminiModel.GEMINI_FLASH, "label": "Gemini 2.0 Flash"},
            {"id": GeminiModel.GEMINI_PRO, "label": "Gemini 1.5 Pro"},
        ],
    },
    {
        "provider": LLMProvider.MISTRAL,
        "provider_label": "Mistral",
        "models": [
            {"id": MistralModel.MISTRAL_SMALL, "label": "Mistral Small"},
            {"id": MistralModel.MISTRAL_MEDIUM, "label": "Mistral Medium"},
            {"id": MistralModel.MISTRAL_LARGE, "label": "Mistral Large"},
        ],
    },
    {
        "provider": LLMProvider.HUGGINGFACE,
        "provider_label": "HuggingFace",
        "models": [
            {"id": HuggingFaceModel.LLAMA3_8B_INSTRUCT, "label": "Llama 3 8B Instruct"},
            {"id": HuggingFaceModel.MIXTRAL_8X7B, "label": "Mixtral 8x7B"},
            {"id": HuggingFaceModel.ZEPHYR_7B, "label": "Zephyr 7B"},
        ],
    },
]