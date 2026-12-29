
import logging

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.agent.rag import generate_rag_answer

router = APIRouter(
    prefix="/ask",
    tags=["RAG Answer Generation"]
)


@router.get("/")
def ask_codebase(
    query: str = Query(min_length=1, max_length=500, pattern=r"\S"),
    limit: int = Query(5, ge=1, le=10),
    repository_id: int | None = None,
    db: Session = Depends(get_db)
):
    try:
        return generate_rag_answer(
            db=db,
            query=query,
            limit=limit,
            repository_id=repository_id
        )

    except RuntimeError as e:
        logging.exception("Ollama request failed")
        raise HTTPException(
            status_code=503,
            detail="Local AI model unavailable. Is Ollama running?"
        ) from e

    except Exception as e:
        logging.exception("RAG generation failed")
        raise HTTPException(
            status_code=500,
            detail="RAG generation failed. Check the server log."
        ) from e
