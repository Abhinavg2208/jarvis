"""macOS application control via osascript, with web fallback for missing apps."""
import subprocess

# Web fallback URLs for common apps that may not be installed natively
WEB_FALLBACKS = {
    "claude": "https://claude.ai/new",
    "chatgpt": "https://chat.openai.com",
    "gpt": "https://chat.openai.com",
    "gemini": "https://gemini.google.com",
    "youtube": "https://youtube.com",
    "gmail": "https://mail.google.com",
    "maps": "https://maps.google.com",
    "whatsapp web": "https://web.whatsapp.com",
}


def _osa(script: str) -> str:
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return (r.stdout or r.stderr).strip()


def _app_exists(app_name: str) -> bool:
    """Check if a macOS application with this name exists."""
    script = f'''
    try
        tell application "Finder" to get application file id (id of application "{app_name}")
        return "yes"
    on error
        return "no"
    end try
    '''
    return "yes" in _osa(script).lower()


def open_app(app_name: str) -> str:
    """Open a native Mac app via `open -a`. Fall back to web URL if not installed."""
    # `open -a` is the most reliable way to launch a Mac app — it returns non-zero
    # if the app doesn't exist, unlike `osascript activate`.
    r = subprocess.run(
        ["open", "-a", app_name],
        capture_output=True, text=True,
    )
    if r.returncode == 0:
        # Also bring it to front
        subprocess.run(
            ["osascript", "-e", f'tell application "{app_name}" to activate'],
            capture_output=True,
        )
        return f"Opened {app_name}"

    # Fallback to web
    key = app_name.lower().strip()
    url = WEB_FALLBACKS.get(key)
    if url:
        from . import chrome
        chrome.new_tab(url)
        return f"{app_name} app not found — opened {url} in Chrome instead"

    return f"Could not open {app_name}: {(r.stderr or '').strip() or 'not installed'}"


def close_app(app_name: str) -> str:
    _osa(f'tell application "{app_name}" to quit')
    return f"Closed {app_name}"


def list_running_apps() -> str:
    out = _osa('tell application "System Events" to get name of (every process whose background only is false)')
    return out or "(none)"
