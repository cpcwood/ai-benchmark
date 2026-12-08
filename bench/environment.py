from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

from bench import claude

BITS_PER_MEGABIT = 1_000_000
BYTES_PER_GIGABYTE = 1024**3


def collect(manual_network: dict | None) -> dict:
    return {
        "os": platform.platform(),
        "chip": _chip(),
        "machine_model": _sysctl("hw.model"),
        "cores": os.cpu_count(),
        "memory_gb": round(_memory_bytes() / BYTES_PER_GIGABYTE),
        "python": platform.python_version(),
        "claude_code": claude.version(),
        "network": manual_network or _measured_network(),
    }


def _chip() -> str | None:
    brand = _sysctl("machdep.cpu.brand_string")
    if brand:
        return brand
    cpuinfo = Path("/proc/cpuinfo")
    if not cpuinfo.exists():
        return platform.processor() or None
    for line in cpuinfo.read_text().splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()
    return None


def _sysctl(name: str) -> str | None:
    if platform.system() != "Darwin":
        return None
    completed = subprocess.run(
        ["sysctl", "-n", name], check=False, capture_output=True, text=True
    )
    return completed.stdout.strip() or None


def _memory_bytes() -> int:
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")


def _measured_network() -> dict | None:
    if not shutil.which("networkQuality"):
        return None
    completed = subprocess.run(
        ["networkQuality", "-c"], check=False, capture_output=True, text=True
    )
    try:
        raw = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return None
    return {
        "source": "networkQuality",
        "download_mbps": round(raw["dl_throughput"] / BITS_PER_MEGABIT, 1),
        "upload_mbps": round(raw["ul_throughput"] / BITS_PER_MEGABIT, 1),
        "base_rtt_ms": round(raw["base_rtt"], 1),
    }
