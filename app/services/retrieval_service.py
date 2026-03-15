import numpy as np
from redis.commands.search.query import Query
from app.core.embedding import encode_query


class RetrievalService:

    def __init__(self, redis_client, embedder):
        self.redis_client = redis_client
        self.embedder = embedder

    def retrieve_context(self, index_name: str, message: str, top_k: int = 5):

        encoded_queries = encode_query(message, self.embedder)

        query = (
            Query(f"(*)=>[KNN {top_k} @vector $query_vector AS vector_score]")
            .sort_by("vector_score")
            .return_fields("vector_score", "description")
            .dialect(2)
        )

        results = self.redis_client.ft(index_name).search(
            query,
            {"query_vector": np.array(encoded_queries, dtype=np.float32).tobytes()},
        ).docs

        context = ""
        for item in results:
            context += item.description + "\n"

        return context