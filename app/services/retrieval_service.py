import numpy as np
import logging
from redis.commands.search.query import Query

from app.core.embedding import encode_query


logger = logging.getLogger(__name__)


class RetrievalService:

    def __init__(self, redis_client, embedder):
        self.redis_client = redis_client
        self.embedder = embedder

        logger.info("RetrievalService initialized")

    def retrieve_context(self, index_name: str, message: str, top_k: int = 5):

        logger.info(
            "Retrieval started | index=%s top_k=%s",
            index_name,
            top_k
        )

        try:

            logger.debug("Encoding query for vector search")

            encoded_queries = encode_query(message, self.embedder)

            query = (
                Query(f"(*)=>[KNN {top_k} @vector $query_vector AS vector_score]")
                .sort_by("vector_score")
                .return_fields("vector_score", "description")
                .dialect(2)
            )

            logger.debug("Executing Redis vector search")

            results = self.redis_client.ft(index_name).search(
                query,
                {"query_vector": np.array(encoded_queries, dtype=np.float32).tobytes()},
            ).docs

            logger.info(
                "Vector search completed | index=%s results=%s",
                index_name,
                len(results)
            )

            context = ""

            for item in results:
                context += item.description + "\n"

            return context

        except Exception:

            logger.exception(
                "Retrieval failed | index=%s message=%s",
                index_name,
                message
            )

            raise