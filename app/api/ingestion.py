import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.db.models import Repository
from app.ingestion.github_loader import clone_repository
from app.ingestion.indexer import index_repository

router = APIRouter(
    prefix="/repositories",
    tags=["Repository Ingestion"]
)


@router.post("/{repository_id}/ingest")
def ingest_repository(
    repository_id: int,
    db: Session = Depends(get_db)
):
    # Row lock: two ingestions of one repository can't run at the same time
    repository = (
        db.query(Repository)
        .filter(Repository.id == repository_id)
        .with_for_update()
        .first()
    )

    if not repository:
        raise HTTPException(status_code=404, detail="Repository not found")

    try:
        local_path = clone_repository(repository.repo_url, repository.id)
        totals = index_repository(db, repository, Path(local_path))
        db.commit()

    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(error)) from error

    except Exception as error:
        db.rollback()
        logging.exception("Ingestion failed")
        raise HTTPException(
            status_code=500, detail="Ingestion failed. Check the server log."
        ) from error

    return {
        "message": "Repository ingested successfully",
        "repository_id": repository.id,
        "repository_name": repository.name,
        **totals
    }
