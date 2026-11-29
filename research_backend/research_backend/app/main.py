import json
import logging
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .errors import AppError, LocalThrottled, ProviderFailure, UpstreamTimeout
from .orchestrator import ResearchOrchestrator
from .providers import FakeReportGenerator, FakeSearchProvider, FakeSummarizer
from .models import ResearchRequest

logger = logging.getLogger(__name__)
app = FastAPI(title="Research Backend", version="0.1.0")

MAX_RAW_BODY_BYTES = 8 * 1024
orchestrator = ResearchOrchestrator(FakeSearchProvider(), FakeSummarizer(), FakeReportGenerator())


def error_response(status: int, code: str, message: str):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})

@app.post("/research")
async def research(request: Request):
    # 1. Content type + raw length before JSON parsing.
    content_type = request.headers.get("content-type", "")
    if content_type.split(";", 1)[0].strip().lower() != "application/json":
        return error_response(415, "unsupported_media_type", "Content-Type must be application/json")

    body = await request.body()
    if len(body) > MAX_RAW_BODY_BYTES:
        return error_response(400, "invalid_request", "Request body exceeds the allowed length")

    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return error_response(400, "invalid_json", "Request body is not valid JSON")

    try:
        request_model = ResearchRequest.model_validate(payload)
    except Exception:
        return error_response(400, "invalid_request", "Request body does not match the request schema")

    try:
        result = orchestrator.run(request_model.topic)
        return JSONResponse(status_code=200, content=result)
    except AppError as exc:
        logger.warning("research request failed: %s", exc.code)
        return error_response(exc.status_code, exc.code, exc.message)
    except Exception:
        # Never expose provider credentials, raw provider errors, or stack traces.
        logger.exception("unexpected application error")
        return error_response(500, "internal_error", "Unexpected application error")
