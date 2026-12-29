from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.retrieval.vector_search import search_similar_chunks

router = APIRouter(
    prefix="/search",
    tags=["Semantic Search"]
)


@router.get("/")
def search_code(
    query: str = Query(min_length=1, max_length=500, pattern=r"\S"),
    limit: int = Query(5, ge=1, le=20),
    repository_id: int | None = None,
    db: Session = Depends(get_db)
):
    results = search_similar_chunks(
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