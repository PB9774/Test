from dataclasses import dataclass
from typing import Protocol

from .models import Finding
from .errors import MalformedModelOutput, ProviderFailure, UpstreamTimeout

@dataclass(frozen=True)
class RetrievedSource:
    title: str
    url: str
    excerpt: str

class SearchProvider(Protocol):
    def searchSources(self, topic: str) -> list[RetrievedSource]: ...

class Summarizer(Protocol):
    def summarizeFindings(self, topic: str, excerpts: list[dict]) -> object: ...

class ReportGenerator(Protocol):
    def generateReport(self, topic: str, findings: list[Finding], source_map: dict[int, RetrievedSource]) -> str: ...

class FakeSearchProvider:
    """Deterministic fake provider for local development and handoff tests."""
    def searchSources(self, topic: str) -> list[RetrievedSource]:
        return [
            RetrievedSource(
                title=f"{topic} — Wikipedia",
                url="https://en.wikipedia.org/wiki/Example",
                excerpt=f"Introduction to {topic}.",
            ),
            RetrievedSource(
                title=f"{topic} overview — Wikipedia",
                url="https://en.wikipedia.org/wiki/Example_2",
                excerpt=f"A second introduction to {topic}.",
            ),
        ]

class FakeSummarizer:
    def summarizeFindings(self, topic: str, excerpts: list[dict]) -> object:
        if not excerpts:
            return []
        # Handoff-friendly finding citing source 3 when available.
        source_id = 3 if len(excerpts) >= 3 else excerpts[0]["id"]
        return [{
            "claim": f"{topic} is represented by the retrieved reference material.",
            "explanation": "This is a fake finding used to exercise orchestration and citation handling.",
            "sources": [source_id],
        }]

class FakeReportGenerator:
    def generateReport(self, topic: str, findings: list[Finding], source_map: dict[int, RetrievedSource]) -> str:
        lines = [f"# Research: {topic}", ""]
        for finding in findings:
            lines += [f"## {finding.claim}", "", finding.explanation, ""]
            citations = []
            for source_id in finding.sources:
                source = source_map.get(source_id)
                if source:
                    citations.append(f"[{source_id}](<{source.url}>)")
            if citations:
                lines += ["Sources: " + ", ".join(citations), ""]
        return "\n".join(lines).rstrip() + "\n"

class ConfigurableFakeSearchProvider:
    """Small test double: replace behavior by assigning result or exception."""
    def __init__(self, result=None, error=None):
        self.result = result if result is not None else []
        self.error = error
    def searchSources(self, topic: str):
        if self.error:
            raise self.error
        return self.result
