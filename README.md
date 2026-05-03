# J.A.R.V.I.S — Local Voice Assistant for macOS

A Tony-Stark-style voice assistant that runs entirely on your Mac. Wake it with **"Hey Jarvis"**, talk to it naturally, and watch it control your computer — open apps, search the web live, send WhatsApp messages, read your Gmail, analyze documents, render charts, set reminders, and more.

Powered by **Claude** (Anthropic) for reasoning and tool-use, **openWakeWord** for offline wake-word detection, **Whisper** for local speech-to-text, and the native macOS `say` command for crisp text-to-speech.

---

## Features

- **Always-listening wake word** — "Hey Jarvis" via openWakeWord (offline, no cloud)
- **Local speech recognition** — Whisper running on-device
- **Continuous conversation** — keep talking after wake; auto-returns to wake mode after silence
- **Animated Siri-style HUD** — concentric warped dot rings, breathing pulse, state-aware colors
- **Tool-using brain** — Claude decides which tool to call and chains actions
- **Live browser actions** — opens real Google searches, switches Chrome tabs, types into Claude.ai / ChatGPT
- **Mac control** — open/close apps, files, shell, volume, battery, Wi-Fi, lock screen, reminders
- **Communication** — send WhatsApp messages by contact name via the native Desktop app
- **Document analysis** — read PDFs, DOCX, and YouTube transcripts; render charts inside the HUD
- **Weather report on boot** — natural one-line briefing after greeting

---

## Project structure

```
jarvis/
├── main.py              # Boot sequence + wake → STT → brain → TTS loop
├── config.py            # Model names, voice, thresholds, contacts
├── wake_word.py         # openWakeWord 'hey_jarvis' detector
├── stt.py               # PyAudio recording + Whisper transcription
├── tts.py               # macOS `say` with auto voice fallback
├── brain.py             # Claude tool-use loop with conversation history
├── ui.py                # Tkinter HUD: animated dot rings + status text
├── tools/
│   ├── __init__.py      # Tool schema registry + dispatcher
│   ├── apps.py          # open_app / close_app (native + web fallback)
│   ├── files.py         # create / read / move / delete / list
│   ├── shell.py         # run_command with deny-list
│   ├── browser.py       # web_search (DuckDuckGo) + open_url
│   ├── chrome.py        # Chrome tabs, search, type, WhatsApp, Gmail
│   ├── system.py        # battery, volume, Wi-Fi, weather, reminders
│   ├── analyze.py       # PDF/DOCX text extraction + YouTube transcript
│   └── chart.py         # Matplotlib charts rendered into the HUD
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Setup

### 1. Clone

```bash
git clone <your-repo-url> jarvis
cd jarvis
```

### 2. System dependencies (macOS)

```bash
brew install portaudio ffmpeg
```

### 3. Python environment

Requires **Python 3.10+** (tested on 3.14).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Download openWakeWord models (one-time)

```bash
python -c "import openwakeword; openwakeword.utils.download_models()"
```

### 5. API key

Get an Anthropic API key from <https://console.anthropic.com>.

```bash
echo 'export ANTHROPIC_API_KEY=sk-ant-...' >> ~/.zshrc
source ~/.zshrc
```

### 6. macOS permissions (one-time)

When you first run Jarvis it will trigger system permission prompts. Allow them all:

- **Microphone** — required (System Settings → Privacy & Security → Microphone)
- **Accessibility** — for sending keystrokes to apps like WhatsApp (System Settings → Privacy & Security → Accessibility)
- **Reminders** — for the reminder tools
- **Automation** — to control Chrome, WhatsApp, Reminders via AppleScript

### 7. Chrome — enable Apple Events JavaScript (for page-reading tools)

In Chrome's menu bar: **View → Developer → Allow JavaScript from Apple Events** → Allow. Required for `chrome_read_page`, `chrome_read_gmail`, and the `chrome_type` JS injector.

### 8. WhatsApp contacts (optional)

Edit `config.py` and fill in the `CONTACTS` dict with names (lowercase) and phone numbers (country code + digits, no `+`):

```python
CONTACTS = {
    "mom": "919876543210",
    "alex": "14155550123",
}
```

You can then say *"Hey Jarvis, send WhatsApp to mom saying running late"*.

---

## Run

```bash
python main.py
```

Jarvis starts silently in the background. Say **"Hey Jarvis"** to begin — the HUD opens with a boot greeting and a weather briefing, then drops into continuous conversation mode. Say *"goodbye Jarvis"* or *"stop Jarvis"* to exit.

---

## Example commands

- *"What's happening in the world?"* → live Google search
- *"Open Claude and build me a todo app"* → opens Claude.ai and types the prompt
- *"Switch to my Gmail tab and check my mail"*
- *"Analyze the resume in my Downloads folder"* → reads the PDF, summarizes, renders a skills chart
- *"Send WhatsApp to mom saying I'll be late"*
- *"Remind me to call the doctor tomorrow at 3 PM"*
- *"What's my battery?"*, *"Lock my screen"*, *"Set volume to 30"*
- *"What's the weather in Tokyo?"*

---

## Configuration

All knobs are in `config.py`:

| Setting              | Default              | Notes                                           |
|----------------------|----------------------|-------------------------------------------------|
| `CLAUDE_MODEL`       | `claude-sonnet-4-5`  | Anthropic model ID                              |
| `WHISPER_MODEL`      | `tiny.en`            | tiny.en / base / small / medium / large         |
| `WAKE_THRESHOLD`     | `0.35`               | Lower = easier to trigger                       |
| `SILENCE_THRESHOLD`  | `450`                | Mic RMS threshold for speech detection          |
| `TTS_VOICE`          | `Daniel`             | macOS `say` voice (auto-falls-back if missing)  |
| `TTS_RATE`           | `175`                | Words per minute                                |
| `HISTORY_MAX_TURNS`  | `20`                 | Conversation history cap                        |
| `CONTACTS`           | `{}`                 | WhatsApp name → phone number map                |

---

## How it works

1. **Boot** — `main.py` starts the assistant thread; the Tk HUD runs on the main thread
2. **Wake** — `wake_word.py` runs openWakeWord on 16 kHz mono mic chunks; triggers when `hey_jarvis` confidence > threshold
3. **Listen** — `stt.py` records mic until ~1.5 s of silence, requires ≥0.4 s of voiced speech, then runs Whisper locally
4. **Think** — `brain.py` sends the transcript to Claude with the full tool registry; loops on `tool_use` blocks until Claude returns plain text
5. **Reply** — output is split into `SPEAK:` (read aloud by `say`) and `DETAIL:` (shown in the HUD)
6. **Repeat** — stays in continuous conversation mode; falls back to wake-word listening after 2 silent turns

---

## Safety notes

- Shell commands matching patterns in `config.SHELL_DANGEROUS` (`rm -rf`, `mkfs`, `shutdown`, etc.) are refused. This is a footgun guard, not a security boundary — don't rely on it for untrusted input.
- The Anthropic API key is read from the `ANTHROPIC_API_KEY` environment variable only. Never commit your key.
- All speech recognition runs on-device. Only the text transcript is sent to Anthropic.

---

## License

MIT
