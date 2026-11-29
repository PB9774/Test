# Research Backend

FastAPI implementation of the synchronous research POST workflow.

## Run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload
```

POST `/research` with:

```json
{"topic":"machine learning"}
```

The default providers are deterministic fakes. Replace `FakeSearchProvider`, `FakeSummarizer`, and `FakeReportGenerator` with real adapters without changing the HTTP orchestration.

## Handoff tests

```bash
pytest -q
```

The test suite covers success, no matches, malformed JSON, unsupported content type, provider failure, timeout, and the source-3 citation/link stability case.
