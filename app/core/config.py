import os
from dotenv import load_dotenv

load_dotenv()

HF_API_KEY: str = os.getenv(
    "HF_API_KEY",
    ""
)

HF_BASE_URL: str = os.getenv(
    "HF_BASE_URL",
    "https://api-inference.huggingface.co/models"
)

HF_MODEL_NAME: str = os.getenv(
    "HF_MODEL_NAME",
    "meta-llama/Meta-Llama-3-8B-Instruct"
)



REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD: str | None = os.getenv("REDIS_PASSWORD", "mypassword")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "compliance_scanner")


