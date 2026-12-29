"""Measure how often retrieval finds the right file.

Run from the project root:  python -m eval.evaluate --repo 2
"""
import argparse
import json
from pathlib import Path

from app.db.database import SessionLocal
from app.db.models import File
from app.retrieval.hybrid_search import hybrid_search
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.vector_search import search_similar_chunks

METHODS = {
    "vector": search_similar_chunks,
    "keyword": search_keyword_chunks,
    "hybrid": hybrid_search,
}
TOP_K = 5


def first_hit(results: list[dict], expected: list[str]) -> int | None:
    """Rank (1-based) of the first chunk from an expected file."""
    for rank, result in enumerate(results, start=1):
        if result["file_path"] in expected:
            return rank
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=int, required=True, help="repository id")
    repository_id = parser.parse_args().repo

    questions = json.loads(
        Path(__file__).with_name("eval_questions.json").read_text(encoding="utf-8")
    )

    with SessionLocal() as db:
        indexed = {
            path for (path,) in
            db.query(File.file_path).filter(File.repository_id == repository_id)
        }
        missing = {p for q in questions for p in q["expected"]} - indexed
        if missing:
            raise SystemExit(f"Re-index first. Not in the index: {sorted(missing)}")

        ranks = {name: [] for name in METHODS}
        for item in questions:
            for name, search in METHODS.items():
                results = search(
                    db=db, query=item["question"],
                    limit=TOP_K, repository_id=repository_id
                )
                ranks[name].append(first_hit(results, item["expected"]))

    total = len(questions)
    print(f"{'method':<10}{'hit@1':>8}{'hit@5':>8}{'MRR@5':>8}")
    for name, found in ranks.items():
        hit1 = sum(r == 1 for r in found) / total
        hit5 = sum(r is not None for r in found) / total
        mrr = sum(1 / r for r in found if r) / total
        print(f"{name:<10}{hit1:>8.0%}{hit5:>8.0%}{mrr:>8.2f}")

    print("\nMissed by hybrid:")
    for item, rank in zip(questions, ranks["hybrid"]):
        if rank is None:
            print(f"  - {item['question']}")


if __name__ == "__main__":
    main()
