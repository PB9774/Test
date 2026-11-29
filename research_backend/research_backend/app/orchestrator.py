import re
from collections import OrderedDict
from typing import Any

from .errors import AppError, MalformedModelOutput, ProviderFailure, UpstreamTimeout
from .models import Finding, PublicFinding, Source
from .providers import RetrievedSource

WS_RE = re.compile(r"\s+")

class ResearchOrchestrator:
    def __init__(self, search_provider, summarizer, report_generator):
        self.search_provider = search_provider
        self.summarizer = summarizer
        self.report_generator = report_generator

    @staticmethod
    def normalize_topic(topic: str) -> str:
        return WS_RE.sub(" ", topic.strip())

    @staticmethod
    def _classify(exc: Exception) -> AppError:
        if isinstance(exc, AppError):
            return exc
        if isinstance(exc, TimeoutError):
            return UpstreamTimeout()
        return ProviderFailure()

    def run(self, topic: str) -> dict[str, Any]:
        normalized = self.normalize_topic(topic)

        try:
            raw_sources = self.search_provider.searchSources(normalized)
        except Exception as exc:
            raise self._classify(exc) from exc

        # Filter blanks and duplicate URLs before assigning IDs.
        usable: list[RetrievedSource] = []
        seen_urls: set[str] = set()
        for source in raw_sources[:5]:
            excerpt = (source.excerpt or "").strip()
            url = (source.url or "").strip()
            if not excerpt or not url or url in seen_urls:
                continue
            seen_urls.add(url)
            usable.append(RetrievedSource(source.title.strip(), url, excerpt))

        numbered = [
            {"id": idx, "title": s.title, "url": s.url, "excerpt": s.excerpt}
            for idx, s in enumerate(usable, start=1)
        ]
        source_map = {item["id"]: usable[item["id"] - 1] for item in numbered}

        if not numbered:
            return self._empty(normalized)

        try:
            raw_findings = self.summarizer.summarizeFindings(normalized, numbered)
            findings = self._validate_findings(raw_findings, source_map)
        except Exception as exc:
            if isinstance(exc, AppError):
                raise
            raise MalformedModelOutput() from exc

        if not findings:
            return self._empty(normalized)

        cited_ids = sorted({sid for finding in findings for sid in finding.sources})
        public_sources = [self._public_source(i, source_map[i]) for i in cited_ids]
        public_findings = [
            PublicFinding(claim=f.claim, explanation=f.explanation, sourceIds=sorted(set(f.sources)))
            for f in findings
        ]

        try:
            markdown = self.report_generator.generateReport(normalized, findings, source_map)
        except Exception as exc:
            raise self._classify(exc) from exc

        return {
            "status": "completed",
            "topic": normalized,
            "findings": [f.model_dump(by_alias=True) for f in public_findings],
            "sources": [s.model_dump() for s in public_sources],
            "markdown": markdown,
        }

    @staticmethod
    def _validate_findings(raw: object, source_map: dict[int, RetrievedSource]) -> list[Finding]:
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise MalformedModelOutput()
        validated: list[Finding] = []
        for item in raw:
            if not isinstance(item, dict):
                raise MalformedModelOutput()
            try:
                finding = Finding.model_validate(item)
            except Exception as exc:
                raise MalformedModelOutput() from exc
            # Unsupported citations are not allowed to leak into output.
            valid_ids = [sid for sid in finding.sources if sid in source_map]
            if not valid_ids:
                continue
            validated.append(finding.model_copy(update={"sources": sorted(set(valid_ids))}))
        return validated

    @staticmethod
    def _public_source(source_id: int, source: RetrievedSource) -> Source:
        return Source(id=source_id, title=source.title, url=source.url, excerpt="")

    @staticmethod
    def _empty(topic: str) -> dict[str, Any]:
        return {
            "status": "completed",
            "topic": topic,
            "findings": [],
            "sources": [],
            "markdown": f"# Research: {topic}\n",
        }
