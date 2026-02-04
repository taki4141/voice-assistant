import speech_recognition as sr
import pyttsx3


class AudioIO:
    def __init__(self) -> None:
        self.recognizer = sr.Recognizer()
        self.engine = pyttsx3.init()
        self._configure_voice()
        self.microphone = sr.Microphone()

        with self.microphone as source:
            print("[audio] Calibrating microphone...")
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            print("[audio] Calibration complete.")

    def _configure_voice(self) -> None:
        voices = self.engine.getProperty("voices")
        preferred = None

        for voice in voices:
            name = (getattr(voice, "name", "") or "").lower()
            if "zira" in name or "female" in name or "woman" in name:
                preferred = voice
                break

        if preferred is not None:
            self.engine.setProperty("voice", preferred.id)
        elif voices:
            self.engine.setProperty("voice", voices[0].id)

        self.engine.setProperty("rate", 175)

    def listen_once(self) -> tuple[str | None, str | None]:
        try:
            with self.microphone as source:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=6)
        except sr.WaitTimeoutError:
            return None, "timeout"

        try:
            text = self.recognizer.recognize_google(audio)
            return text, None
        except sr.UnknownValueError:
            return None, "unknown"
        except sr.RequestError as exc:
            print(f"[error] Speech recognition failed: {exc}")
            return None, "request"

    def speak(self, text: str) -> None:
        self.engine.say(text)
        self.engine.runAndWait()

    def stop(self) -> None:
        self.engine.stop()
