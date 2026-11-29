from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_TOPIC_LENGTH = 200

class ResearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=1, max_length=MAX_TOPIC_LENGTH)

    @field_validator("topic")
    @classmethod
    def topic_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("topic must not be blank")
        return value

class Source(BaseModel):
    id: int
    title: str
    url: str
    excerpt: str

class Finding(BaseModel):
    # Internal AI boundary model. Public response uses sourceIds.
    claim: str
    explanation: str
    sources: list[int] = Field(min_length=1)

class PublicFinding(BaseModel):
    claim: str
    explanation: str
    sourceIds: list[int] = Field(min_length=1)

class CompletedResponse(BaseModel):
    status: Literal["completed"]
    topic: str
    findings: list[PublicFinding]
    sources: list[Source]
    markdown: str

class EmptyResponse(BaseModel):
    status: Literal["completed"]
    topic: str
    findings: list[PublicFinding]
    sources: list[Source]
    markdown: str

class ErrorEnvelope(BaseModel):
    error: dict
