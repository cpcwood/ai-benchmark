from __future__ import annotations

import subprocess
from pathlib import Path


def fetch(cache: Path, repository: str, commit: str) -> Path:
    checkout = cache / f"{repository.rsplit('/', 1)[1]}-{commit[:12]}"
    if checkout.exists():
        return checkout
    checkout.mkdir(parents=True)
    for arguments in (
        ["init", "-q"],
        ["fetch", "-q", "--depth", "1", repository, commit],
        ["checkout", "-q", "FETCH_HEAD"],
    ):
        subprocess.run(["git", *arguments], cwd=checkout, check=True)
    return checkout
