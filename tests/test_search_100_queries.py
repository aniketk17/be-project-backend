from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest
import requests

from .eval_config import EvalConfig, load_config
from .headings_loader import load_headings, repo_root_from_tests_dir


@dataclass
class SearchCaseResult:
    query: str
    ok: bool
    status_code: Optional[int]
    latency_ms: Optional[int]
    error: Optional[str]


@dataclass
class SearchRunReport:
    config: Dict[str, Any]
    total: int
    ok: int
    failed: int
    avg_latency_ms: Optional[float]
    results: List[Dict[str, Any]]


def _server_reachable(base_url: str, timeout_s: float) -> bool:
    # No health endpoint exists; a 404 still proves the server is up.
    try:
        r = requests.get(f"{base_url}/__does_not_exist__", timeout=timeout_s)
        return r.status_code in (200, 404)
    except requests.RequestException:
        return False


def _parse_json_response_text(text: str) -> Dict[str, Any]:
    """
    `/search` returns `model_dump_json()` (a JSON string). Flask may send it as a
    string body with `application/json` or `text/html`; handle both.
    """
    text = text.strip()
    return json.loads(text)


def _validate_search_payload(payload: Dict[str, Any]) -> Optional[str]:
    required = ["title", "description", "impact", "audit", "remediation"]
    missing = [k for k in required if k not in payload]
    if missing:
        return f"Missing keys: {missing}"

    for k in required:
        if not isinstance(payload[k], str) or not payload[k].strip():
            return f"Field `{k}` must be a non-empty string"

    audit = payload["audit"]
    remediation = payload["remediation"]

    # Very lightweight sanity checks; we don't execute scripts here.
    if "PASS" not in audit and "FAIL" not in audit:
        return "Audit script does not mention PASS/FAIL"

    if "systemctl" in audit or "systemctl" in remediation:
        return "Scripts contain `systemctl` (the app prompt says avoid it in containers)"

    return None


def _write_report(report: SearchRunReport, repo_root: Path) -> Path:
    out_dir = repo_root / "test_reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "search_100_report.json"
    out_path.write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")
    return out_path


@pytest.mark.parametrize("endpoint", ["/search"])
def test_search_100_queries(endpoint: str) -> None:
    cfg: EvalConfig = load_config()
    tests_dir = Path(__file__).resolve().parent
    repo_root = repo_root_from_tests_dir(tests_dir)

    if not _server_reachable(cfg.base_url, timeout_s=min(cfg.timeout_s, 10)):
        pytest.skip(f"Backend not reachable at {cfg.base_url}. Start redis_rag.py first.")

    headings = load_headings(repo_root)
    if not headings:
        pytest.skip("No headings found to test.")

    sample_size = min(cfg.sample_size, len(headings))
    rng = random.Random(cfg.seed)
    sample = headings[:]
    rng.shuffle(sample)
    sample = sample[:sample_size]

    results: list[SearchCaseResult] = []
    latencies: list[int] = []

    url = f"{cfg.base_url}{endpoint}"
    session = requests.Session()

    # If the Redis vector index isn't created yet (via POST /embed), /search will 500.
    # Detect that once and skip with a clear message.
    try:
        smoke = session.post(
            url,
            json={"user_id": cfg.user_id, "message": sample[0]},
            timeout=min(cfg.timeout_s, 30),
        )
        if smoke.status_code == 500 and "No vector index found" in smoke.text:
            pytest.skip(
                f"Redis vector index not found for user_id={cfg.user_id}. "
                "Run POST /embed first to create the index, then re-run tests."
            )
    except requests.RequestException:
        # If smoke fails due to transient issues, the loop below will surface it.
        pass

    for q in sample:
        t0 = time.perf_counter()
        try:
            resp = session.post(
                url,
                json={"user_id": cfg.user_id, "message": q},
                timeout=cfg.timeout_s,
            )
            latency_ms = int((time.perf_counter() - t0) * 1000)

            if resp.status_code != 200:
                results.append(
                    SearchCaseResult(
                        query=q,
                        ok=False,
                        status_code=resp.status_code,
                        latency_ms=latency_ms,
                        error=f"HTTP {resp.status_code}: {resp.text[:300]}",
                    )
                )
                continue

            try:
                payload = resp.json()
            except Exception:
                payload = _parse_json_response_text(resp.text)

            err = _validate_search_payload(payload)
            if err:
                results.append(
                    SearchCaseResult(
                        query=q,
                        ok=False,
                        status_code=resp.status_code,
                        latency_ms=latency_ms,
                        error=err,
                    )
                )
                continue

            latencies.append(latency_ms)
            results.append(
                SearchCaseResult(
                    query=q,
                    ok=True,
                    status_code=resp.status_code,
                    latency_ms=latency_ms,
                    error=None,
                )
            )
        except requests.RequestException as e:
            latency_ms = int((time.perf_counter() - t0) * 1000)
            results.append(
                SearchCaseResult(
                    query=q,
                    ok=False,
                    status_code=None,
                    latency_ms=latency_ms,
                    error=str(e),
                )
            )

    ok = sum(1 for r in results if r.ok)
    failed = len(results) - ok
    avg_latency = (sum(latencies) / len(latencies)) if latencies else None

    report = SearchRunReport(
        config=asdict(cfg),
        total=len(results),
        ok=ok,
        failed=failed,
        avg_latency_ms=avg_latency,
        results=[asdict(r) for r in results],
    )
    out_path = _write_report(report, repo_root)

    # Make failures actionable in CI/dev runs.
    assert failed == 0, f"{failed}/{len(results)} queries failed. See report: {out_path}"

