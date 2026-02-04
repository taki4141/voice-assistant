import re
import webbrowser
from datetime import datetime
from pathlib import Path

from utils import (
    create_text_file,
    format_date,
    format_day,
    format_duration,
    get_battery_level,
    get_system_summary,
    lock_workstation,
    normalize_url,
    open_app_or_url,
    open_app_by_name,
    open_downloads_folder,
    open_uri,
    open_vs_code,
    parse_duration,
    restart_computer,
    search_for_file,
    set_volume,
    sleep_computer,
)


def handle_command(text: str, state) -> tuple[str | None, bool, dict | None]:
    cleaned = text.strip()
    action: dict | None = None

    if not cleaned:
        return None, False, None

    if cleaned in {"cancel", "cancel that", "nevermind", "never mind"}:
        if state.pending_input:
            state.pending_input = None
            return "Cancelled.", False, None
        if state.pending_action:
            state.pending_action = None
            return "Cancelled.", False, None
        return "Nothing to cancel.", False, None

    if cleaned == "confirm restart":
        if state.consume_pending_action("restart"):
            if restart_computer():
                return "Restarting in a few seconds.", False, None
            return "I couldn't restart the computer.", False, None
        return "No restart request is pending.", False, None

    if "turn on" in cleaned:
        if state.is_on:
            return "I'm already on.", False, None
        state.turn_on()
        return "I'm online.", False, None

    if "turn off" in cleaned:
        if not state.is_on:
            return None, False, None
        state.turn_off()
        return "Going offline.", False, None

    if not state.is_on:
        return None, False, None

    if state.pending_input == "reminder":
        state.pending_input = None
        state.add_reminder(cleaned)
        return f"Reminder saved: {cleaned}.", False, None

    if state.pending_input == "timer":
        state.pending_input = None
        seconds = parse_duration(cleaned)
        if seconds is None:
            return "Tell me how long. For example, 5 minutes.", False, None
        label = "timer"
        action = {"type": "start_timer", "seconds": seconds, "label": label}
        return f"Timer set for {format_duration(seconds)}.", False, action

    if state.pending_input == "search_file":
        state.pending_input = None
        name = cleaned
        roots = [Path.cwd(), Path.home() / "Downloads", Path.home() / "Desktop"]
        results = search_for_file(name, roots)
        if results:
            first = results[0]
            return f"I found {first.name} in {first.parent}.", False, None
        return "I couldn't find that file.", False, None

    if state.pending_input == "create_file":
        state.pending_input = None
        path = create_text_file(cleaned, Path.cwd())
        return f"Created {path.name}.", False, None

    if "help" in cleaned or "what can you do" in cleaned or "commands" in cleaned:
        return (
            "Commands include: open YouTube, open Google, open Spotify, open Discord, open Gmail, "
            "open GitHub, open VS Code, what's the date, what day is it, battery level, system info, "
            "volume up or down or mute, set a timer, cancel timer, what timers are running, "
            "set a reminder, open downloads folder, search for file, create a text file, "
            "what's on my screen, "
            "lock my computer, sleep the computer, restart computer, repeat that, stop talking, exit.",
            False,
            None,
        )

    if cleaned in {"stealth mode", "silent mode"}:
        state.voice_mode = "stealth"
        return "Stealth mode enabled.", False, None

    if cleaned in {"verbose mode"}:
        state.voice_mode = "verbose"
        return "Verbose mode enabled.", False, None

    if cleaned in {"normal mode"}:
        state.voice_mode = "normal"
        return "Normal mode enabled.", False, None

    if "repeat that" in cleaned:
        if state.last_response:
            return state.last_response, False, None
        return "I don't have anything to repeat.", False, None

    if "stop talking" in cleaned:
        action = {"type": "stop_talking"}
        return None, False, action

    if (
        "what s the date" in cleaned
        or "whats the date" in cleaned
        or "what is the date" in cleaned
        or "what date is it" in cleaned
    ):
        return f"Today's date is {format_date()}.", False, None

    if "what day is it" in cleaned or "what day is today" in cleaned or "whats the day" in cleaned:
        return f"Today is {format_day()}.", False, None

    if "battery level" in cleaned:
        return get_battery_level(), False, None

    if "system info" in cleaned:
        return get_system_summary(), False, None

    if "what s on my screen" in cleaned or "what is on my screen" in cleaned or "take a screenshot" in cleaned:
        action = {"type": "screenshot"}
        return "Taking a screenshot.", False, action

    if "volume up" in cleaned:
        ok = set_volume("up")
        return ("Volume up." if ok else "I couldn't change the volume."), False, None

    if "volume down" in cleaned:
        ok = set_volume("down")
        return ("Volume down." if ok else "I couldn't change the volume."), False, None

    if "volume mute" in cleaned or cleaned == "mute":
        ok = set_volume("mute")
        return ("Muted." if ok else "I couldn't mute the volume."), False, None

    if "open youtube" in cleaned:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube.", False, None

    if "open google" in cleaned:
        webbrowser.open("https://www.google.com")
        return "Opening Google.", False, None

    if "open spotify" in cleaned:
        open_app_or_url("spotify:", "https://open.spotify.com")
        return "Opening Spotify.", False, None

    if "open discord" in cleaned:
        open_app_or_url("discord:", "https://discord.com/app")
        return "Opening Discord.", False, None

    if "open gmail" in cleaned:
        open_uri("https://mail.google.com")
        return "Opening Gmail.", False, None

    if "open github" in cleaned:
        open_uri("https://github.com")
        return "Opening GitHub.", False, None

    if cleaned.startswith("open website "):
        target = cleaned.replace("open website", "", 1).strip()
        url = normalize_url(target)
        if not url:
            return "Tell me the website address.", False, None
        open_uri(url)
        return f"Opening {url}.", False, None

    if cleaned.startswith("open url "):
        target = cleaned.replace("open url", "", 1).strip()
        url = normalize_url(target)
        if not url:
            return "Tell me the website address.", False, None
        open_uri(url)
        return f"Opening {url}.", False, None

    if cleaned.startswith("open app "):
        target = cleaned.replace("open app", "", 1).strip()
        if not target:
            return "Which app should I open?", False, None
        if open_app_by_name(target):
            return f"Opening {target}.", False, None
        return "I couldn't open that app.", False, None

    if "open vs code" in cleaned or "open vscode" in cleaned:
        if open_vs_code():
            return "Opening Visual Studio Code.", False, None
        open_uri("https://code.visualstudio.com")
        return "Opening Visual Studio Code.", False, None

    if "what time is it" in cleaned or "time is it" in cleaned or cleaned == "time":
        now = datetime.now().strftime("%I:%M %p").lstrip("0")
        return f"It's {now}.", False, None

    if "set a timer" in cleaned:
        seconds = parse_duration(cleaned)
        if seconds is None:
            state.pending_input = "timer"
            return "For how long?", False, None
        label = "timer"
        action = {"type": "start_timer", "seconds": seconds, "label": label}
        return f"Timer set for {format_duration(seconds)}.", False, action

    if "cancel timer" in cleaned:
        action = {"type": "cancel_timers"}
        return "Cancelling timers.", False, action

    if "what timers are running" in cleaned or "timers are running" in cleaned:
        timers = state.list_timers()
        if not timers:
            return "No timers are running.", False, None
        formatted = ", ".join(f"{label} ({format_duration(remaining)})" for label, remaining in timers)
        return f"Running timers: {formatted}.", False, None

    if "set a reminder" in cleaned:
        match = re.search(r"set a reminder(?: to| that)? (.+)", cleaned)
        if not match:
            state.pending_input = "reminder"
            return "What should I remind you about?", False, None
        reminder = match.group(1).strip()
        state.add_reminder(reminder)
        return f"Reminder saved: {reminder}.", False, None

    if "open downloads folder" in cleaned:
        open_downloads_folder()
        return "Opening Downloads.", False, None

    match = re.search(r"search for file called (.+)", cleaned)
    if not match:
        match = re.search(r"search for file named (.+)", cleaned)
    if match:
        name = match.group(1).strip()
        roots = [Path.cwd(), Path.home() / "Downloads", Path.home() / "Desktop"]
        results = search_for_file(name, roots)
        if results:
            first = results[0]
            return f"I found {first.name} in {first.parent}.", False, None
        return "I couldn't find that file.", False, None
    if "search for file" in cleaned:
        state.pending_input = "search_file"
        return "What file name should I search for?", False, None

    match = re.search(r"create a text file called (.+)", cleaned)
    if not match:
        match = re.search(r"create a text file named (.+)", cleaned)
    if match:
        filename = match.group(1).strip()
        path = create_text_file(filename, Path.cwd())
        return f"Created {path.name}.", False, None
    if "create a text file" in cleaned:
        state.pending_input = "create_file"
        return "What should the file be called?", False, None

    if "lock my computer" in cleaned or "lock the computer" in cleaned:
        if lock_workstation():
            return "Locking your computer.", False, None
        return "I couldn't lock the computer.", False, None

    if "sleep the computer" in cleaned or "sleep my computer" in cleaned:
        if sleep_computer():
            return "Putting the computer to sleep.", False, None
        return "I couldn't put the computer to sleep.", False, None

    if "restart computer" in cleaned or "restart my computer" in cleaned:
        state.set_pending_action("restart")
        return "Restart requested. Say confirm restart to proceed or cancel to abort.", False, None

    if cleaned in {"exit", "quit"}:
        return "Goodbye.", True, None

    return None, False, None
