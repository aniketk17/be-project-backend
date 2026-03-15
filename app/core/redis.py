from typing import Any, Dict, List

import redis

from .config import REDIS_HOST, REDIS_PORT, REDIS_PASSWORD


redis_client = redis.Redis(
    host=REDIS_HOST,
    port=6379,
    decode_responses=True
)


def cache_to_redis(client: redis.Redis, docs, user_id: str) -> List[Any]:
    pipeline = client.pipeline()
    for i, description in enumerate(docs, start=1):
        content: Dict[str, str] = {
            "description": description.page_content,
        }
        redis_key = f"{user_id}:{i:03}"
        pipeline.json().set(redis_key, "$", content)
    res = pipeline.execute()
    return res


def sort_by_keys(user_id: str, client: redis.Redis):
    keys = sorted(client.keys(f"{user_id}:*"))
    return keys


def get_info(client: redis.Redis, user_id: str):
    info = client.ft(f"{user_id}").info()
    num_docs = info.get("num_docs")
    indexing_failures = info.get("hash_indexing_failures")
    print(num_docs, indexing_failures)


__all__ = ["redis_client", "cache_to_redis", "sort_by_keys", "get_info"]

