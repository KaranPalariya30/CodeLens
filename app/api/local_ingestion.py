
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.db.dependencies import get_db
from app.db.models import Repository
from app.ingestion.indexer import index_repository


router = APIRouter(
    prefix="/repositories",
    tags=["Local Repository Ingestion"]
)


class LocalIngestionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    local_path: str = Field(min_length=1)


@router.post("/local-ingest")
def ingest_local_repository(
    request: LocalIngestionRequest,
    db: Session = Depends(get_db)
):
    local_path = Path(request.local_path).expanduser().resolve()
    allowed_root = settings.LOCAL_INGEST_ROOT.expanduser().resolve()

    if not local_path.is_relative_to(allowed_root):
        raise HTTPException(
            status_code=403,
            detail="Folder is outside LOCAL_INGEST_ROOT (set it in .env)"
        )

    if not local_path.is_dir():
        raise HTTPException(status_code=400, detail="Local directory does not exist")

    try:
        local_url = "local://" + local_path.as_posix()

        repository = (
            db.query(Repository)
            .filter(Repository.repo_url == local_url)
            .with_for_update()
            .first()
        )

        if not repository:
            repository = Repository(
                name=request.name,
                repo_url=local_url,
                description="Locally indexed repository"
            )
            db.add(repository)
            db.flush()
        else:
            repository.name = request.name

        totals = index_repository(db, repository, local_path)
        db.commit()

    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(error)) from error

    except Exception as error:
        db.rollback()
        logging.exception("Local ingestion failed")
        raise HTTPException(
            status_code=500, detail="Local ingestion failed. Check the server log."
        ) from error

    return {
        "message": "Local repository ingested successfully",
        "repository_id": repository.id,
        "repository_name": repository.name,
        **totals
    }
