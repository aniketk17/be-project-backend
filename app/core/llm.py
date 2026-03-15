from huggingface_hub import InferenceClient
from pydantic import BaseModel, ValidationError
from langchain.output_parsers import PydanticOutputParser
import re, json
from .config import HF_API_KEY, HF_MODEL_NAME
from openai import OpenAI

client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_API_KEY,
)

class Remedy(BaseModel):
    title: str
    description: str
    impact: str
    audit: str
    remediation: str


parser = PydanticOutputParser(pydantic_object=Remedy)


def ask_llm(prompt: str) -> str:
    completion = client.chat.completions.create(
        model="meta-llama/Meta-Llama-3-8B-Instruct",
        messages=[
            {"role": "user", "content": prompt}
        ],
        max_tokens=700,
        temperature=0.2,
        top_p=0.9,
    )

    return completion.choices[0].message.content


def extract_json_from_response(response_text: str):
    """
    Extracts the first valid JSON object from an LLM response.
    Handles markdown blocks and extra text.
    """
    try:
        # Remove markdown code blocks
        cleaned = re.sub(r"```json|```", "", response_text)

        # Find JSON object
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)

        if not match:
            raise ValueError("No JSON object found")

        json_str = match.group(0)

        # Parse JSON
        return json.loads(json_str)

    except Exception as e:
        raise ValueError(f"Invalid JSON format: {e}")


__all__ = ["Remedy", "parser", "ask_llm", "ValidationError", extract_json_from_response]