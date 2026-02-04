from __future__ import annotations

import ctypes
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path


WAKE_WORD = "friday"
WAKE_WORDS = {WAKE_WORD, "frida", "freda", "freddy", "freddie"}


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def contains_wake_word(text: str) -> bool:
    words = set(text.split())
    return any(word in words for word in WAKE_WORDS)


def strip_wake_word(text: str) -> str:
    parts = [p for p in text.split() if p not in WAKE_WORDS]
    return " ".join(parts)


def parse_duration(text: str) -> int | None:
    matches = re.findall(r"(\d+)\s*(second|seconds|minute|minutes|hour|hours)", text)
    if not matches:
        return None
    total = 0
    for value, unit in matches:
        amount = int(value)
        if unit.startswith("second"):
            total += amount
        elif unit.startswith("minute"):
            total += amount * 60
        elif unit.startswith("hour"):
            total += amount * 3600
    return total if total > 0 else None


def format_duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} seconds"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes} minutes"
    hours = minutes // 60
    rem_minutes = minutes % 60
    if rem_minutes:
        return f"{hours} hours {rem_minutes} minutes"
    return f"{hours} hours"


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]+", "", name).strip()
    return cleaned or "note"


def open_downloads_folder() -> None:
    downloads = Path.home() / "Downloads"
    os.startfile(downloads)


def search_for_file(filename: str, roots: list[Path], max_results: int = 5) -> list[Path]:
    results: list[Path] = []
    target = filename.lower()
    for root in roots:
        if not root.exists():
            continue
        for current, _dirs, files in os.walk(root):
            for file in files:
                if file.lower() == target:
                    results.append(Path(current) / file)
                    if len(results) >= max_results:
                        return results
    return results


def create_text_file(name: str, directory: Path) -> Path:
    filename = sanitize_filename(name)
    if not filename.lower().endswith(".txt"):
        filename += ".txt"
    path = directory / filename
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("")
    return path


def _get_system_power_status() -> int | None:
    class SYSTEM_POWER_STATUS(ctypes.Structure):
        _fields_ = [
            ("ACLineStatus", ctypes.c_byte),
            ("BatteryFlag", ctypes.c_byte),
            ("BatteryLifePercent", ctypes.c_byte),
            ("SystemStatusFlag", ctypes.c_byte),
            ("BatteryLifeTime", ctypes.c_ulong),
            ("BatteryFullLifeTime", ctypes.c_ulong),
        ]

    status = SYSTEM_POWER_STATUS()
    if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)) == 0:
        return None
    if status.BatteryLifePercent == 255:
        return None
    return int(status.BatteryLifePercent)


def get_battery_level() -> str:
    percent = _get_system_power_status()
    if percent is None:
        return "Battery level is unavailable."
    return f"Battery is at {percent}%."


def get_system_summary() -> str:
    cpu_name = ""
    try:
        result = subprocess.run(
            ["wmic", "cpu", "get", "Name"],
            capture_output=True,
            text=True,
            check=False,
        )
        lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        if len(lines) >= 2:
            cpu_name = lines[1]
    except Exception:
        cpu_name = ""

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    mem = MEMORYSTATUSEX()
    mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    total_gb = 0
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)) != 0:
        total_gb = int(mem.ullTotalPhys / (1024**3))

    parts = []
    if cpu_name:
        parts.append(f"CPU: {cpu_name}")
    else:
        parts.append(f"CPU cores: {os.cpu_count() or 'unknown'}")
    if total_gb:
        parts.append(f"RAM: {total_gb} GB")
    return " | ".join(parts)


def get_memory_status() -> tuple[int | None, int | None, int | None]:
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    mem = MEMORYSTATUSEX()
    mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)) == 0:
        return None, None, None
    total_gb = int(mem.ullTotalPhys / (1024**3))
    avail_gb = int(mem.ullAvailPhys / (1024**3))
    used_gb = max(0, total_gb - avail_gb)
    percent = int(mem.dwMemoryLoad)
    return used_gb, total_gb, percent


def get_cpu_load_percent() -> int | None:
    try:
        result = subprocess.run(
            ["wmic", "cpu", "get", "LoadPercentage", "/value"],
            capture_output=True,
            text=True,
            check=False,
        )
    except Exception:
        return None
    if result.returncode != 0:
        return None
    for line in result.stdout.splitlines():
        line = line.strip()
        if line.lower().startswith("loadpercentage"):
            _, value = line.split("=", 1)
            value = value.strip()
            if value.isdigit():
                return int(value)
    return None


def get_live_system_stats() -> str:
    cpu = get_cpu_load_percent()
    used_gb, total_gb, mem_pct = get_memory_status()
    parts = []
    parts.append(f"CPU {cpu}%" if cpu is not None else "CPU --")
    if used_gb is not None and total_gb is not None and mem_pct is not None:
        parts.append(f"RAM {used_gb}/{total_gb} GB ({mem_pct}%)")
    else:
        parts.append("RAM --")
    return " | ".join(parts)


def _send_media_key(vk_code: int) -> None:
    user32 = ctypes.windll.user32
    user32.keybd_event(vk_code, 0, 0, 0)
    user32.keybd_event(vk_code, 0, 2, 0)


def set_volume(action: str) -> bool:
    vk = {
        "up": 0xAF,
        "down": 0xAE,
        "mute": 0xAD,
    }.get(action)
    if vk is None:
        return False
    try:
        _send_media_key(vk)
        return True
    except Exception:
        return False


def open_vs_code() -> bool:
    try:
        subprocess.Popen(["code"])
        return True
    except Exception:
        return False


def open_uri(uri: str) -> None:
    import webbrowser

    webbrowser.open(uri)


def normalize_url(raw: str) -> str | None:
    raw = raw.strip()
    if not raw:
        return None
    if re.match(r"^https?://", raw, re.IGNORECASE):
        return raw
    if re.match(r"^[a-z0-9][a-z0-9.-]+\.[a-z]{2,}(/.*)?$", raw, re.IGNORECASE):
        return f"https://{raw}"
    return None


def is_safe_app_name(name: str) -> bool:
    name = name.strip()
    if not name or len(name) > 60:
        return False
    if any(ch in name for ch in "\\/\"'`|&<>"):
        return False
    return bool(re.match(r"^[a-zA-Z0-9 _.-]+$", name))


def open_app_by_name(name: str) -> bool:
    if not is_safe_app_name(name):
        return False
    try:
        subprocess.Popen(["cmd", "/c", "start", "", name], shell=False)
        return True
    except Exception:
        return False


def capture_screenshot_bytes() -> bytes | None:
    try:
        from PIL import ImageGrab
    except Exception:
        return None

    try:
        screenshot = ImageGrab.grab()
    except Exception:
        return None
    try:
        from io import BytesIO

        buffer = BytesIO()
        screenshot.save(buffer, format="PNG")
        return buffer.getvalue()
    except Exception:
        return None


def open_app_or_url(app_uri: str, fallback_url: str) -> None:
    try:
        os.startfile(app_uri)
        return
    except Exception:
        open_uri(fallback_url)


def lock_workstation() -> bool:
    try:
        return ctypes.windll.user32.LockWorkStation() != 0
    except Exception:
        return False


def sleep_computer() -> bool:
    try:
        subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
        return True
    except Exception:
        return False


def restart_computer() -> bool:
    try:
        subprocess.Popen(["shutdown", "/r", "/t", "5"])
        return True
    except Exception:
        return False


def format_date() -> str:
    now = datetime.now()
    return now.strftime("%B %d, %Y")


def format_day() -> str:
    now = datetime.now()
    return now.strftime("%A")
