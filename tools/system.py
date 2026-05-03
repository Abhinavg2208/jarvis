"""macOS system controls."""
import subprocess


def _run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    return (r.stdout or r.stderr).strip()


def _osa(script: str) -> str:
    return _run(["osascript", "-e", script])


def get_battery() -> str:
    return _run(["pmset", "-g", "batt"])


def set_volume(level: int) -> str:
    level = max(0, min(100, int(level)))
    _osa(f"set volume output volume {level}")
    return f"Volume set to {level}"


def get_volume() -> str:
    out = _osa("output volume of (get volume settings)")
    return f"Volume is {out}"


def lock_screen() -> str:
    subprocess.run(
        ["pmset", "displaysleepnow"], capture_output=True
    )
    return "Screen locked"


def create_reminder(title: str, when: str = "", notes: str = "", list_name: str = "Reminders") -> str:
    """Create a reminder in the macOS Reminders app.
    `when` is an ISO-ish local time string like '2026-04-09 18:30' or '' for no date.
    """
    from datetime import datetime
    props = [f'name:"{title.replace(chr(34), chr(39))}"']
    if notes:
        props.append(f'body:"{notes.replace(chr(34), chr(39))}"')
    if when:
        # Try a few common formats
        dt = None
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %I:%M %p", "%Y-%m-%dT%H:%M",
                    "%m/%d/%Y %H:%M", "%m/%d/%Y %I:%M %p"):
            try:
                dt = datetime.strptime(when.strip(), fmt)
                break
            except ValueError:
                continue
        if dt:
            ds = dt.strftime("%A, %B %-d, %Y %-I:%M:%S %p")
            props.append(f'remind me date:date "{ds}"')
    props_str = "{" + ", ".join(props) + "}"
    script = f'''
    tell application "Reminders"
        try
            set targetList to list "{list_name}"
        on error
            set targetList to default list
        end try
        tell targetList to make new reminder with properties {props_str}
    end tell
    return "created"
    '''
    out = _osa(script)
    if "error" in out.lower():
        return f"Failed to create reminder: {out}"
    return f"Reminder created: {title}" + (f" for {when}" if when else "")


def list_reminders(list_name: str = "Reminders", include_completed: bool = False) -> str:
    """List upcoming reminders."""
    comp_filter = "" if include_completed else "whose completed is false"
    script = f'''
    tell application "Reminders"
        try
            set targetList to list "{list_name}"
        on error
            set targetList to default list
        end try
        set out to ""
        repeat with r in (reminders of targetList {comp_filter})
            set rName to name of r
            try
                set rDate to remind me date of r as string
            on error
                set rDate to "no date"
            end try
            set out to out & rName & " — " & rDate & linefeed
        end repeat
        return out
    end tell
    '''
    return _osa(script).strip() or "(no reminders)"


def get_weather(location: str = "") -> str:
    """Get a short weather report via wttr.in (free, no API key)."""
    import urllib.request, urllib.parse
    loc = urllib.parse.quote(location)
    url = f"https://wttr.in/{loc}?format=%l:+%C+%t+feels+like+%f+humidity+%h"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.79"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return r.read().decode("utf-8", errors="replace").strip()
    except Exception as e:
        return f"Weather unavailable: {e}"


def get_wifi() -> str:
    return _run([
        "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport",
        "-I",
    ]) or _run(["networksetup", "-getairportnetwork", "en0"])
