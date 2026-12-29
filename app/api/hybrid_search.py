from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.retrieval.hybrid_search import hybrid_search

router = APIRouter(
    prefix="/hybrid-search",
    tags=["Hybrid Search"]
)


@router.get("/")
def search_codebase(
    query: str = Query(min_length=1, max_length=500, pattern=r"\S"),
    limit: int = Query(5, ge=1, le=20),
    repository_id: int | None = None,
    db: Session = Depends(get_db)
):
    results = hybrid_search(
        db=db,
        query=query,
        limit=limit,
        repository_id=repository_id
    )

    return {
        "query": query,
        "total_results": len(results),
        "results": results
    }
