from pathlib import Path

from sqlalchemy.orm import Session

from app.db.models import Repository, File, Chunk
from app.ingestion.chunker import chunk_file
from app.ingestion.embedder import generate_embeddings
from app.ingestion.file_scanner import scan_repository


def read_source_file(file_path: Path) -> str:
    """
    Read source files safely, handling UTF-8 and UTF-16 encodings.
    Remove NUL characters before storing content in PostgreSQL.
    """

    raw_content = file_path.read_bytes()

    if raw_content.startswith((b"\xff\xfe", b"\xfe\xff")):
        content = raw_content.decode("utf-16", errors="ignore")

    elif raw_content.count(b"\x00") > len(raw_content) * 0.1:
        content = raw_content.decode("utf-16", errors="ignore")

    else:
        content = raw_content.decode("utf-8", errors="ignore")

    return content.replace("\x00", "")


def index_repository(db: Session, repository: Repository, root: Path) -> dict:
    """Replace a repository's index. The caller commits or rolls back."""

    scanned_files = scan_repository(str(root))

    # Check before deleting, so a bad run can't wipe a good index
    if not scanned_files:
        raise ValueError("No supported source files found")

    old_file_ids = db.query(File.id).filter(File.repository_id == repository.id)

    db.query(Chunk).filter(Chunk.file_id.in_(old_file_ids)).delete(
        synchronize_session=False
    )
    db.query(File).filter(File.repository_id == repository.id).delete(
        synchronize_session=False
    )

    total_files = total_chunks = skipped_files = 0

    for file_info in scanned_files:
        try:
            content = read_source_file(root / file_info["file_path"])
        except (OSError, UnicodeError):
            skipped_files += 1
            continue

        if not content.strip():
            skipped_files += 1
            continue

        chunks = chunk_file(content, chunk_size=50, overlap=10)
        embeddings = generate_embeddings([chunk["content"] for chunk in chunks])

        new_file = File(
            repository_id=repository.id,
            file_path=file_info["file_path"],
            language=file_info["language"]
        )
        db.add(new_file)
        db.flush()

        db.add_all([
            Chunk(file_id=new_file.id, embedding=embedding, **chunk)
            for chunk, embedding in zip(chunks, embeddings, strict=True)
        ])

        total_files += 1
        total_chunks += len(chunks)

    return {
        "total_files": total_files,
        "total_chunks": total_chunks,
        "total_embeddings": total_chunks,
        "skipped_files": skipped_files
    }
