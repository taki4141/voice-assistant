import threading

from audio import AudioIO
from ai_router import propose_command
from commands import handle_command
from llm import generate_reply
from state import AssistantState
from ui import FridayUI
from utils import capture_screenshot_bytes, contains_wake_word, normalize_text, strip_wake_word
from vision import analyze_image


def assistant_loop(stop_event: threading.Event, ui: FridayUI) -> None:
    audio = AudioIO()
    state = AssistantState()

    def speak(text: str) -> None:
        if not text:
            return
        if state.voice_mode == "stealth":
            return
        ui.post(ui.set_speaking, True)
        audio.speak(text)
        ui.post(ui.set_speaking, False)

    print("[friday] Ready. Say 'friday' to begin.")
    ui.post(ui.set_status, state.is_on)
    ui.post(ui.set_active, state.is_on)
    ui.post(ui.set_response, "Friday online.")
    speak("Friday online.")
    state.set_last_response("Friday online.")

    while not stop_event.is_set():
        ui.post(ui.set_listening, True)
        text, error = audio.listen_once()
        ui.post(ui.set_listening, False)

        if stop_event.is_set():
            break

        if text is None:
            if state.is_on and state.should_say_missed():
                if error == "request":
                    message = "Speech recognition is unavailable. Check your internet connection."
                elif error == "unknown":
                    message = "I didn't catch that."
                else:
                    message = ""
                if message:
                    print(f"[friday] {message}")
                    ui.post(ui.set_response, message)
                    speak(message)
                    state.set_last_response(message)
            continue

        normalized = normalize_text(text)
        ui.post(ui.set_last_heard, normalized)
        contains_wake = contains_wake_word(normalized)

        if not contains_wake:
            continue

        ui.post(ui.flash_wake)
        cleaned = strip_wake_word(normalized).strip()
        if cleaned:
            ui.post(ui.set_last_heard, cleaned)
        else:
            ui.post(ui.set_last_heard, "friday")

        if not cleaned:
            continue

        response, should_exit, action = handle_command(cleaned, state)
        ui.post(ui.set_status, state.is_on)
        ui.post(ui.set_active, state.is_on)

        if action and action.get("type") == "stop_talking":
            audio.stop()
            response = "Okay."
        elif action and action.get("type") == "start_timer":
            seconds = int(action.get("seconds", 0))
            label = str(action.get("label", "")).strip()

            def _timer_fired(_timer_id: str, timer_label: str, _seconds: int) -> None:
                message = f"{timer_label.capitalize()} finished." if timer_label else "Timer finished."
                print(f"[friday] {message}")
                ui.post(ui.set_response, message)
                speak(message)
                state.set_last_response(message)

            if seconds > 0:
                state.add_timer(seconds, label, _timer_fired)
        elif action and action.get("type") == "cancel_timers":
            count = state.cancel_all_timers()
            response = f"Cancelled {count} timer{'s' if count != 1 else ''}."
        elif action and action.get("type") == "screenshot":
            image_bytes = capture_screenshot_bytes()
            if image_bytes:
                vision_reply = analyze_image(image_bytes, "Describe what's on my screen briefly.")
                response = vision_reply or "I captured the screen."
            else:
                response = "I couldn't capture the screen."

        if response:
            print(f"[friday] {response}")
            ui.post(ui.set_response, response)
            speak(response)
            state.set_last_response(response)
        else:
            if action is None:
                routed = propose_command(cleaned)
                if routed:
                    routed_clean = normalize_text(routed)
                    response, should_exit, action = handle_command(routed_clean, state)
                    ui.post(ui.set_status, state.is_on)
                    ui.post(ui.set_active, state.is_on)
                    if response:
                        print(f"[friday] {response}")
                        ui.post(ui.set_response, response)
                        speak(response)
                        state.set_last_response(response)
                    elif action and action.get("type") == "stop_talking":
                        audio.stop()
                        response = "Okay."
                        print(f"[friday] {response}")
                        ui.post(ui.set_response, response)
                        speak(response)
                        state.set_last_response(response)
                    elif action and action.get("type") == "start_timer":
                        seconds = int(action.get("seconds", 0))
                        label = str(action.get("label", "")).strip()

                        def _timer_fired(_timer_id: str, timer_label: str, _seconds: int) -> None:
                            message = f"{timer_label.capitalize()} finished." if timer_label else "Timer finished."
                            print(f"[friday] {message}")
                            ui.post(ui.set_response, message)
                            speak(message)
                            state.set_last_response(message)

                        if seconds > 0:
                            state.add_timer(seconds, label, _timer_fired)
                    elif action and action.get("type") == "cancel_timers":
                        count = state.cancel_all_timers()
                        response = f"Cancelled {count} timer{'s' if count != 1 else ''}."
                        print(f"[friday] {response}")
                        ui.post(ui.set_response, response)
                        speak(response)
                        state.set_last_response(response)
                    elif action and action.get("type") == "screenshot":
                        image_bytes = capture_screenshot_bytes()
                        if image_bytes:
                            vision_reply = analyze_image(image_bytes, "Describe what's on my screen briefly.")
                            response = vision_reply or "I captured the screen."
                        else:
                            response = "I couldn't capture the screen."
                        print(f"[friday] {response}")
                        ui.post(ui.set_response, response)
                        speak(response)
                        state.set_last_response(response)
                else:
                    llm_reply = generate_reply(cleaned, state.voice_mode)
                    if llm_reply:
                        print(f"[friday] {llm_reply}")
                        ui.post(ui.set_response, llm_reply)
                        speak(llm_reply)
                        state.set_last_response(llm_reply)
                    elif state.is_on and state.should_say_missed():
                        print("[friday] I didn't catch that.")
                        ui.post(ui.set_response, "I didn't catch that.")
                        speak("I didn't catch that.")
            elif state.is_on and state.should_say_missed():
                print("[friday] I didn't catch that.")
                ui.post(ui.set_response, "I didn't catch that.")
                speak("I didn't catch that.")

        if should_exit:
            stop_event.set()
            break

    ui.post(ui.close)


def main() -> None:
    stop_event = threading.Event()
    ui = FridayUI(on_close=stop_event.set)

    worker = threading.Thread(target=assistant_loop, args=(stop_event, ui), daemon=True)
    worker.start()

    ui.run()
    stop_event.set()
    worker.join(timeout=2)


if __name__ == "__main__":
    main()
