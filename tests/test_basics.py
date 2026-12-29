import tempfile
import unittest
from pathlib import Path

from app.ingestion.chunker import chunk_file
from app.ingestion.file_scanner import scan_repository
from app.ingestion.github_loader import normalize_github_url


class BasicTests(unittest.TestCase):
    def test_chunks_overlap(self):
        chunks = chunk_file("\n".join(map(str, range(100))), 50, 10)
        self.assertEqual(
            [(c["start_line"], c["end_line"]) for c in chunks],
            [(1, 50), (41, 90), (81, 100)],
        )

    def test_only_github_urls(self):
        self.assertEqual(
            normalize_github_url("https://github.com/a/b.git"),
            "https://github.com/a/b",
        )
        for bad in ["http://127.0.0.1/x", "file:///etc", "https://github.com.evil.io/a/b"]:
            with self.assertRaises(ValueError):
                normalize_github_url(bad)

    def test_scanner_skips_lock_files(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.py").write_text("x = 1")
            (Path(folder) / "package-lock.json").write_text("{}")
            self.assertEqual(
                [f["file_path"] for f in scan_repository(folder)], ["a.py"]
            )


if __name__ == "__main__":
    unittest.main()
