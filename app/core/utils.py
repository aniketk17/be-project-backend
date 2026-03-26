from pydantic import BaseModel, ValidationError
from langchain.output_parsers import PydanticOutputParser
import re

class Remedy(BaseModel):
    title: str
    description: str
    impact: str
    audit: str
    remediation: str


parser = PydanticOutputParser(pydantic_object=Remedy)


def extract_json(text):

    # if already dict just return
    if isinstance(text, dict):
        return text

    # extract JSON using regex
    match = re.search(r'\{[\s\S]*\}', text)

    if match:
        return match.group()

    raise ValueError("No JSON found in LLM response")

__all__ = ["Remedy", "parser", "ask_llm", "ValidationError", "extract_json"]