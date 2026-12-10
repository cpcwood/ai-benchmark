from __future__ import annotations

import tempfile
from pathlib import Path

from bench import claude

REQUEST = claude.Request(
    prompt=(
        "Write an 800 word explanation of how TCP congestion control works, "
        "covering slow start, congestion avoidance, fast retransmit and fast recovery."
    ),
    flags=["--tools", ""],
    timeout_seconds=600,
)


def attempt(session: claude.Session) -> dict:
    with tempfile.TemporaryDirectory() as temporary:
        return claude.run(REQUEST, session, Path(temporary))
