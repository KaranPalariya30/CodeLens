
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.ingestion.github_loader import normalize_github_url


class RepositoryCreate(BaseModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=255
    )

    repo_url: str = Field(..., max_length=500)

    description: str | None = None

    @field_validator("repo_url")
    @classmethod
    def github_only(cls, value: str) -> str:
        return normalize_github_url(value)


class RepositoryResponse(BaseModel):
    id: int
    name: str
    repo_url: str
    description: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
