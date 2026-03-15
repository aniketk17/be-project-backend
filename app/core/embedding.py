from typing import List

import numpy as np
from redis.commands.search.field import TextField, VectorField
from redis.commands.search.indexDefinition import IndexDefinition, IndexType
from sentence_transformers import SentenceTransformer

from .redis import redis_client


embedder = SentenceTransformer("msmarco-distilbert-base-v4")


def generate_embeddings_to_redis(client, keys, user_id: str, model: SentenceTransformer):
    descriptions = client.json().mget(keys, "$.description")
    descriptions = [item for sublist in descriptions for item in sublist]

    embeddings: List[List[float]] = (
        model.encode(descriptions).astype(np.float32).tolist()
    )
    pipeline = client.pipeline()

    for key, embedding in zip(keys, embeddings):
        pipeline.json().set(key, "$.description_embeddings", embedding)

    res = pipeline.execute()

    vector_dimension = len(embeddings[0])
    schema = (
        TextField("$.description", as_name="description"),
        VectorField(
            "$.description_embeddings",
            "FLAT",
            {
                "TYPE": "FLOAT32",
                "DIM": vector_dimension,
                "DISTANCE_METRIC": "COSINE",
            },
            as_name="vector",
        ),
    )

    definition = IndexDefinition(
        prefix=[f"{user_id}:"],
        index_type=IndexType.JSON,
    )
    res = client.ft(user_id).create_index(fields=schema, definition=definition)
    return res


def encode_query(user_query: str, model: SentenceTransformer):
    encoded_queries = model.encode(user_query).astype(np.float32).tolist()
    return encoded_queries


__all__ = ["embedder", "generate_embeddings_to_redis", "encode_query", "redis_client"]

