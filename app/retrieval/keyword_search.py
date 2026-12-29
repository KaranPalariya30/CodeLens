
from sqlalchemy import text
from sqlalchemy.orm import Session


def search_keyword_chunks(
    db: Session,
    query: str,
    limit: int = 5,
    repository_id: int | None = None
) -> list[dict]:

    sql = text("""
        -- Match ANY query word; plainto_tsquery alone requires ALL of them
        WITH q AS (
            SELECT
                replace(plainto_tsquery('english', :query)::text, '&', '|')::tsquery AS code,
                replace(plainto_tsquery('simple', :query)::text, '&', '|')::tsquery AS path
        )

        SELECT
            chunks.id AS chunk_id,
            chunks.content,
            chunks.start_line,
            chunks.end_line,
            files.file_path,
            files.language,

            (
                ts_rank(
                    to_tsvector('english', chunks.content),
                    q.code
                )
                +
                2 * ts_rank(
                    to_tsvector(
                        'simple',
                        regexp_replace(files.file_path, '[^A-Za-z0-9]+', ' ', 'g')
                    ),
                    q.path
                )
            ) AS relevance

        FROM chunks

        CROSS JOIN q

        JOIN files
            ON chunks.file_id = files.id

        WHERE
            (
                to_tsvector('english', chunks.content) @@ q.code
                OR to_tsvector(
                    'simple',
                    regexp_replace(files.file_path, '[^A-Za-z0-9]+', ' ', 'g')
                ) @@ q.path
            )
            AND (
                CAST(:repository_id AS integer) IS NULL
                OR files.repository_id = :repository_id
            )

        ORDER BY relevance DESC

        LIMIT :limit
    """)

    results = db.execute(
        sql,
        {
            "query": query,
            "limit": limit,
            "repository_id": repository_id
        }
    ).mappings().all()

    return [
        {
            "chunk_id": row["chunk_id"],
            "file_path": row["file_path"],
            "language": row["language"],
            "start_line": row["start_line"],
            "end_line": row["end_line"],
            "content": row["content"],
            "relevance": round(float(row["relevance"]), 4)
        }
        for row in results
    ]
