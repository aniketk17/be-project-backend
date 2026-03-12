## Backend evaluation tests (100 queries)

### What this does

- Reads headings from `docs/extracted_headings_linux.json` (fallback: `extracted_headings_linux.json`)
- Samples 100 headings (deterministic seed)
- Calls `POST /search` on the running backend
- Validates the returned JSON shape and basic script sanity
- Writes a report to `test_reports/search_100_report.json`

### Prerequisites

- Backend running: `python redis_rag.py`
- Redis running and the vector index for `BACKEND_USER_ID` already created via `POST /embed`

### Install test deps

```bash
pip install pytest requests
```

### Run

From `d:\BE Project\code\backend`:

```bash
pytest
```

### Config (optional)

- `BACKEND_BASE_URL` (default `http://localhost:5000`)
- `BACKEND_USER_ID` (default `centOS`)
- `EVAL_SAMPLE_SIZE` (default `100`)
- `EVAL_RANDOM_SEED` (default `1337`)
- `EVAL_TIMEOUT_S` (default `180`)

