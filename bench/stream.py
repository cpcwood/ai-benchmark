from __future__ import annotations

import tempfile
from pathlib import Path

from bench import claude

PROMPT = (
    "Write an 800 word explanation of how TCP congestion control works, "
    "covering slow start, congestion avoidance, fast retransmit and fast recovery."
)
FLAGS = ["--tools", ""]


def attempt(session: claude.Session) -> dict:
    with tempfile.TemporaryDirectory() as temporary:
        return claude.run(PROMPT, session, FLAGS, Path(temporary))
