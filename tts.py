"""Text-to-speech using the macOS `say` command. Auto-picks a working voice."""
import logging
import subprocess

import config

log = logging.getLogger(__name__)

_resolved_voice: str | None = None


def _list_voices() -> list[str]:
    try:
        r = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=5)
        names = []
        for line in r.stdout.splitlines():
            # Format: "Alex                en_US    # Most people recognize me..."
            if line.strip():
                names.append(line.split()[0])
        return names
    except Exception:
        return []


def _resolve_voice() -> str:
    global _resolved_voice
    if _resolved_voice:
        return _resolved_voice
    voices = _list_voices()
    preferred = [config.TTS_VOICE, "Alex", "Daniel", "Oliver", "Fred", "Samantha"]
    for v in preferred:
        if v in voices:
            _resolved_voice = v
            log.info("TTS voice resolved to: %s", v)
            return v
    # Fallback: use system default
    _resolved_voice = ""
    log.warning("No preferred TTS voice found — using system default")
    return ""


def speak(text: str) -> None:
    if not text:
        return
    log.info("Jarvis: %s", text)
    voice = _resolve_voice()
    cmd = ["say", "-r", str(config.TTS_RATE)]
    if voice:
        cmd += ["-v", voice]
    cmd.append(text)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            log.error("say exited %d: %s", r.returncode, r.stderr.strip())
            print(f"[TTS error code {r.returncode}] {r.stderr.strip()}")
    except Exception as e:
        log.error("TTS error: %s", e)
        print(f"[TTS error] {e}")
