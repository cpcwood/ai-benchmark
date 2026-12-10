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
        "performance_cores": _number(_sysctl("hw.perflevel0.physicalcpu")),
        "efficiency_cores": _number(_sysctl("hw.perflevel1.physicalcpu")),
        "memory_gb": round(_memory_bytes() / BYTES_PER_GIGABYTE),
        "power": _power(),
        "load_average_1m": round(os.getloadavg()[0], 2),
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
    return _output(["sysctl", "-n", name]) or None


def _number(text: str | None) -> int | None:
    return int(text) if text and text.isdigit() else None


def _memory_bytes() -> int:
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")


def _power() -> dict | None:
    if not shutil.which("pmset"):
        return None
    return {
        "on_battery": "Battery Power" in _output(["pmset", "-g", "batt"]),
        "low_power_mode": "lowpowermode         1" in _output(["pmset", "-g"]),
    }


def _measured_network() -> dict | None:
    if not shutil.which("networkQuality"):
        return None
    try:
        raw = json.loads(_output(["networkQuality", "-c"]))
    except json.JSONDecodeError:
        return None
    return {
        "source": "networkQuality",
        "download_mbps": round(raw["dl_throughput"] / BITS_PER_MEGABIT, 1),
        "upload_mbps": round(raw["ul_throughput"] / BITS_PER_MEGABIT, 1),
        "base_rtt_ms": round(raw["base_rtt"], 1),
        "responsiveness_rpm": round(raw["responsiveness"]),
        "download_flows": raw["dl_flows"],
        "upload_flows": raw["ul_flows"],
    }


def _output(command: list[str]) -> str:
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    return completed.stdout.strip()
