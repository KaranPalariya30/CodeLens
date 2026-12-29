
import os
import re
import shutil
import stat
from pathlib import Path

from git import Repo, GitCommandError


BASE_DIR = Path(__file__).resolve().parents[2] / "data" / "repos"

GITHUB_URL = re.compile(
    r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?"
)


def normalize_github_url(url: str) -> str:
    """Allow only public GitHub repo URLs, so the server can't be
    tricked into requesting internal addresses (SSRF)."""
    match = GITHUB_URL.fullmatch(url.strip())
    if not match:
        raise ValueError(
            "Only https://github.com/<owner>/<repository> URLs are supported"
        )
    return f"https://github.com/{match[1]}/{match[2]}"


def remove_readonly(func, path, exc_info):
    """Allow deletion of read-only files on Windows."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_repository_folder(repo_path: Path):
    """Safely remove an existing cloned repository."""
    if repo_path.exists():
        shutil.rmtree(repo_path, onerror=remove_readonly)


def clone_repository(repo_url: str, repository_id: int) -> str:
    """
    Clone a GitHub repository into the local data/repos directory.
    Returns the absolute local path.
    """

    repo_url = normalize_github_url(repo_url)
    BASE_DIR.mkdir(parents=True, exist_ok=True)

    repo_path = BASE_DIR / str(repository_id)

    # Remove previous clone if it exists
    remove_repository_folder(repo_path)

    try:
        Repo.clone_from(
            repo_url,
            repo_path,
            depth=1
        )

        return str(repo_path.resolve())

    except GitCommandError as error:
        remove_repository_folder(repo_path)

        raise ValueError(
            f"Unable to clone repository: {error}"
        ) from error
