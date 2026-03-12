from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class EvalConfig:
    base_url: str
    user_id: str
    sample_size: int
    seed: int
    timeout_s: float


def load_config() -> EvalConfig:
    base_url = os.environ.get("BACKEND_BASE_URL", "http://localhost:5000").rstrip("/")
    user_id = os.environ.get("BACKEND_USER_ID", "centOS")
    sample_size = int(os.environ.get("EVAL_SAMPLE_SIZE", "100"))
    seed = int(os.environ.get("EVAL_RANDOM_SEED", "1337"))
    timeout_s = float(os.environ.get("EVAL_TIMEOUT_S", "180"))
    return EvalConfig(
        base_url=base_url,
        user_id=user_id,
        sample_size=sample_size,
        seed=seed,
        timeout_s=timeout_s,
    )

