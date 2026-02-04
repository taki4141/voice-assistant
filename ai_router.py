import os
import re
import subprocess


ALLOWED_EXACT = {
    "open youtube",
    "open google",
    "open spotify",
    "open discord",
    "open gmail",
    "open github",
    "open vs code",
    "what time is it",
    "what's the date",
    "what day is it",
    "battery level",
    "system info",
    "what's on my screen",
    "take a screenshot",
    "volume up",
    "volume down",
    "volume mute",
    "cancel timer",
    "what timers are running",
    "set a reminder",
    "open downloads folder",
    "lock my computer",
    "sleep the computer",
    "restart computer",
    "repeat that",
    "stop talking",
    "help",
    "turn on",
    "turn off",
    "exit",
}

ALLOWED_PATTERNS = [
    re.compile(r"^set a timer for .+$"),
    re.compile(r"^set a reminder(?: to| that)? .+$"),
    re.compile(r"^search for file called .+$"),
    re.compile(r"^create a text file called .+$"),
    re.compile(r"^open website .+$"),
    re.compile(r"^open url .+$"),
    re.compile(r"^open app .+$"),
]

SYSTEM_PROMPT = (
    "You are a command router. Choose exactly one command from the allowed list, "
    "or reply NONE if the user wants general information or conversation. "
    "Output a single line:\n"
    "COMMAND: <command>\n"
    "or\n"
    "NONE\n"
    "Allowed commands:\n"
    "- open youtube\n"
    "- open google\n"
    "- open spotify\n"
    "- open discord\n"
    "- open gmail\n"
    "- open github\n"
    "- open vs code\n"
    "- open website <url>\n"
    "- open app <name>\n"
    "- what time is it\n"
    "- what's the date\n"
    "- what day is it\n"
    "- battery level\n"
    "- system info\n"
    "- what's on my screen\n"
    "- take a screenshot\n"
    "- volume up\n"
    "- volume down\n"
    "- volume mute\n"
    "- set a timer for <duration>\n"
    "- cancel timer\n"
    "- what timers are running\n"
    "- set a reminder to <text>\n"
    "- open downloads folder\n"
    "- search for file called <name>\n"
    "- create a text file called <name>\n"
    "- lock my computer\n"
    "- sleep the computer\n"
    "- restart computer\n"
    "- repeat that\n"
    "- stop talking\n"
    "- help\n"
    "- turn on\n"
    "- turn off\n"
    "- exit\n"
)


def _is_allowed(command: str) -> bool:
    if command in ALLOWED_EXACT:
        return True
    return any(pattern.match(command) for pattern in ALLOWED_PATTERNS)


def propose_command(text: str) -> str | None:
    prompt = f"{SYSTEM_PROMPT}\nUser: {text}\n"
    model = os.environ.get("FRIDAY_OLLAMA_MODEL", "gemma3:4b")
    try:
        result = subprocess.run(
            ["ollama", "run", model, prompt],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=12,
            check=False,
        )
    except Exception:
        return None

    if result.returncode != 0:
        return None

    output = (result.stdout or "").strip()
    if not output:
        return None

    for line in output.splitlines():
        line = line.strip()
        if line == "NONE":
            return None
        if line.startswith("COMMAND:"):
            command = line[len("COMMAND:") :].strip().strip('"')
            if _is_allowed(command):
                return command
            return None
    return None
