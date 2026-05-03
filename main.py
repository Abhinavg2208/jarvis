"""Jarvis main loop: wake word → STT → Claude → tools → TTS, with animated HUD."""
import logging
import sys
import threading
import time

import re

import config
from wake_word import WakeWordDetector
import stt
import tts
import ui
from brain import Brain


def _split_reply(reply: str) -> tuple[str, str]:
    """Parse 'SPEAK: ...\\nDETAIL: ...' format. Falls back gracefully."""
    speak_match = re.search(r"SPEAK:\s*(.+?)(?:\n|$)", reply, re.IGNORECASE)
    detail_match = re.search(r"DETAIL:\s*(.+)", reply, re.IGNORECASE | re.DOTALL)
    speak = speak_match.group(1).strip() if speak_match else reply.strip()
    detail = detail_match.group(1).strip() if detail_match else reply.strip()
    return speak, detail

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
log = logging.getLogger("jarvis")


def assistant_loop():
    try:
        brain = Brain()
    except Exception as e:
        log.error("Failed to init brain: %s", e)
        ui.quit_ui()
        return

    # Preload Whisper so first query isn't slow
    log.info("Preloading Whisper model...")
    stt._get_model()
    log.info("Whisper ready")

    try:
        detector = WakeWordDetector()
    except Exception as e:
        log.error("Failed to init wake word: %s", e)
        ui.quit_ui()
        return

    def say(text: str):
        detector.pause()
        ui.set_state("speaking")
        ui.set_status("Jarvis")
        ui.set_text(text)
        tts.speak(text)
        detector.resume()

    # Start hidden — wait silently for the first wake word, then do the boot greeting
    import subprocess as _sp
    from tools import system as _sys
    log.info("Jarvis ready — waiting for wake word to begin boot sequence...")
    ui.hide()
    detector.listen()  # blocks until "Hey Jarvis"

    # === Boot sequence — runs AFTER first wake word ===
    ui.show()
    ui.set_state("thinking")
    ui.set_status("booting...")
    try:
        _sp.Popen(["afplay", "/System/Library/Sounds/Glass.aiff"])
    except Exception:
        pass

    try:
        weather = _sys.get_weather("")
    except Exception:
        weather = ""

    weather_sentence = ""
    if weather and "unavailable" not in weather.lower():
        try:
            weather_sentence = brain.ask(
                f"Give a single natural spoken sentence summarizing this weather for Abhinav. "
                f"No SPEAK/DETAIL format — just one plain sentence, no preamble. "
                f"Data: {weather}"
            ).strip()
        except Exception:
            weather_sentence = f"Current weather: {weather}"

    ui.set_state("speaking")
    ui.set_status("Online")
    full_greeting = "All systems running smoothly and ready to go, Abhinav."
    if weather_sentence:
        full_greeting += " " + weather_sentence
    full_greeting += " So, what are we working on today?"
    ui.set_text(full_greeting)
    say(full_greeting)

    MAX_SILENT_TURNS = 2  # after this many empty recordings in a row, go back to wake word
    skip_wake_once = True  # boot greeting already happened after the first wake

    try:
        while True:
            # === Wake word phase ===
            if skip_wake_once:
                skip_wake_once = False
            else:
                ui.set_state("idle")
                ui.set_status("Listening for wake word")
                ui.set_text("Say 'Hey Jarvis'")
                detector.listen()

                ui.show()
                ui.set_state("listening")
                ui.set_status("Listening")
                ui.set_text("Yes, Abhinav?")
                say("Yes Abhinav")

            # === Continuous conversation phase ===
            silent_turns = 0
            while True:
                ui.set_state("listening")
                ui.set_status("Listening")
                ui.set_text("Go ahead, I'm listening.")
                detector.pause()
                time.sleep(0.25)  # let PortAudio release the stream cleanly

                try:
                    text = stt.listen_and_transcribe()
                except Exception as e:
                    log.error("STT error: %s", e)
                    ui.set_state("error")
                    say("I had trouble hearing you.")
                    break

                if not text:
                    silent_turns += 1
                    if silent_turns >= MAX_SILENT_TURNS:
                        log.info("No speech — back to wake word")
                        break
                    ui.set_state("listening")
                    ui.set_text("(still listening...)")
                    continue

                silent_turns = 0
                ui.set_state("thinking")
                ui.set_status("You said")
                ui.set_text(text)

                if any(q in text.lower() for q in ("goodbye jarvis", "shut down jarvis", "exit jarvis", "stop jarvis")):
                    say("Goodbye, Abhinav.")
                    return

                ui.set_status("Thinking")
                try:
                    reply = brain.ask(text)
                except Exception as e:
                    log.error("Brain error: %s", e)
                    ui.set_state("error")
                    say("Something went wrong with my brain.")
                    break

                speak_line, detail_line = _split_reply(reply)
                ui.set_state("speaking")
                ui.set_status("Jarvis")
                ui.set_text(detail_line)
                say(speak_line)
                # Loop back — listen for next question immediately, no wake word needed
    except KeyboardInterrupt:
        log.info("Interrupted")
    finally:
        try:
            detector.close()
        except Exception:
            pass
        ui.quit_ui()
        log.info("Jarvis stopped.")


def main():
    log.info("Starting Jarvis...")
    t = threading.Thread(target=assistant_loop, daemon=True)
    t.start()
    ui.run_mainloop()  # blocks on main thread
    sys.exit(0)


if __name__ == "__main__":
    main()
