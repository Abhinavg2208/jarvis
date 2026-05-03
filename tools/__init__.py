"""Jarvis tool registry. Exposes TOOLS schema and dispatch()."""
from . import apps, files, shell, browser, system, chrome, analyze, chart

TOOLS = [
    {
        "name": "open_app",
        "description": "Open a macOS application by name (e.g. 'Safari', 'Notes').",
        "input_schema": {
            "type": "object",
            "properties": {"app_name": {"type": "string"}},
            "required": ["app_name"],
        },
    },
    {
        "name": "close_app",
        "description": "Quit a macOS application by name.",
        "input_schema": {
            "type": "object",
            "properties": {"app_name": {"type": "string"}},
            "required": ["app_name"],
        },
    },
    {
        "name": "list_running_apps",
        "description": "List currently running GUI applications.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "create_file",
        "description": "Create or overwrite a file with given text content.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "read_file",
        "description": "Read a text file and return its contents.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    {
        "name": "move_file",
        "description": "Move or rename a file.",
        "input_schema": {
            "type": "object",
            "properties": {"src": {"type": "string"}, "dst": {"type": "string"}},
            "required": ["src", "dst"],
        },
    },
    {
        "name": "delete_file",
        "description": "Delete a file.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    {
        "name": "list_directory",
        "description": "List contents of a directory.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    {
        "name": "run_shell_command",
        "description": "Run a shell command on macOS and return stdout/stderr. Dangerous commands are blocked.",
        "input_schema": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
    {
        "name": "web_search",
        "description": "Search the web with DuckDuckGo and return top results.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "open_url",
        "description": "Open a URL in the default browser.",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "get_battery_status",
        "description": "Get current battery level and charging state.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "set_volume",
        "description": "Set system output volume (0-100).",
        "input_schema": {
            "type": "object",
            "properties": {"level": {"type": "integer"}},
            "required": ["level"],
        },
    },
    {
        "name": "get_volume",
        "description": "Get current system output volume.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "lock_screen",
        "description": "Lock the Mac screen.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_weather",
        "description": "Get a short current weather report via wttr.in. Pass an empty location to auto-detect the user's city by IP.",
        "input_schema": {
            "type": "object",
            "properties": {"location": {"type": "string"}},
        },
    },
    {
        "name": "create_reminder",
        "description": "Create a reminder in macOS Reminders.app. Use when user says 'remind me to X at Y', 'set a reminder', etc. Parse natural-language times into the 'when' field as 'YYYY-MM-DD HH:MM' (24h) in local time. Today's date is available from context.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "when": {"type": "string", "description": "ISO-ish local time 'YYYY-MM-DD HH:MM' or empty for no date"},
                "notes": {"type": "string"},
                "list_name": {"type": "string", "description": "Reminder list name (default 'Reminders')"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "list_reminders",
        "description": "List upcoming (uncompleted) reminders from the macOS Reminders app.",
        "input_schema": {
            "type": "object",
            "properties": {
                "list_name": {"type": "string"},
                "include_completed": {"type": "boolean"},
            },
        },
    },
    {
        "name": "get_wifi",
        "description": "Get current Wi-Fi network name and status.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "chrome_list_tabs",
        "description": "List all open Google Chrome tabs across all windows (with title and URL).",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "chrome_new_tab",
        "description": "Open a new Chrome tab at the given URL.",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "chrome_switch_tab",
        "description": "Switch to the first Chrome tab whose title or URL matches the query.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "chrome_close_tab",
        "description": "Close the first Chrome tab whose title or URL matches the query.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "chrome_current_tab",
        "description": "Return the title and URL of the active Chrome tab.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "chrome_read_page",
        "description": "Return the visible text of the active Chrome tab. Use this when the user asks what's on the page.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "chrome_type",
        "description": "Type text into whatever Chrome window/field is currently focused. Optionally press Enter. Use this to fill in prompts on sites like claude.ai, chatgpt.com, search boxes, etc. after opening the tab.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "press_enter": {"type": "boolean"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "chrome_google_search",
        "description": "Open a new Chrome tab and run a live Google search for the query. Use this when the user says 'search for X', 'google X', or wants to SEE results in the browser.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "analyze_file",
        "description": "Extract and return the full text content of a PDF, DOCX, TXT, or MD file so you can analyze it (e.g. a resume, contract, report). Use when user asks to analyze/review/summarize a file.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path to the file (e.g. ~/Downloads/resume.pdf)"}},
            "required": ["path"],
        },
    },
    {
        "name": "analyze_youtube",
        "description": "Fetch the transcript of a YouTube video so you can analyze/summarize it. Accepts a URL or video ID.",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "show_chart",
        "description": "Render a chart inside the Jarvis window. Use this to visualize data from your analysis (e.g. resume skills breakdown, topic distribution, sentiment scores, sentiment over time). Chart appears below the text panel.",
        "input_schema": {
            "type": "object",
            "properties": {
                "chart_type": {"type": "string", "enum": ["bar", "horizontal_bar", "pie", "line"]},
                "labels": {"type": "array", "items": {"type": "string"}},
                "values": {"type": "array", "items": {"type": "number"}},
                "title": {"type": "string"},
            },
            "required": ["chart_type", "labels", "values"],
        },
    },
    {
        "name": "send_whatsapp",
        "description": "Send a WhatsApp message via the native WhatsApp Desktop app. Accepts either a contact NAME from the user's saved contacts (e.g. 'mom', 'alex') OR a phone number with country code digits only (e.g. '919876543210'). Prefer the name when the user says one.",
        "input_schema": {
            "type": "object",
            "properties": {
                "phone_or_name": {"type": "string", "description": "Contact name or phone number with country code"},
                "message": {"type": "string"},
            },
            "required": ["phone_or_name", "message"],
        },
    },
    {
        "name": "chrome_read_gmail",
        "description": "Open Gmail in Chrome and return the top ~10 inbox subjects/senders. Use when the user asks to check mail.",
        "input_schema": {"type": "object", "properties": {}},
    },
]


_DISPATCH = {
    "open_app": lambda a: apps.open_app(a["app_name"]),
    "close_app": lambda a: apps.close_app(a["app_name"]),
    "list_running_apps": lambda a: apps.list_running_apps(),
    "create_file": lambda a: files.create_file(a["path"], a["content"]),
    "read_file": lambda a: files.read_file(a["path"]),
    "move_file": lambda a: files.move_file(a["src"], a["dst"]),
    "delete_file": lambda a: files.delete_file(a["path"]),
    "list_directory": lambda a: files.list_directory(a["path"]),
    "run_shell_command": lambda a: shell.run_command(a["command"]),
    "web_search": lambda a: browser.web_search(a["query"]),
    "open_url": lambda a: browser.open_url(a["url"]),
    "get_battery_status": lambda a: system.get_battery(),
    "set_volume": lambda a: system.set_volume(int(a["level"])),
    "get_volume": lambda a: system.get_volume(),
    "lock_screen": lambda a: system.lock_screen(),
    "get_wifi": lambda a: system.get_wifi(),
    "get_weather": lambda a: system.get_weather(a.get("location", "")),
    "create_reminder": lambda a: system.create_reminder(
        a["title"], a.get("when", ""), a.get("notes", ""), a.get("list_name", "Reminders")
    ),
    "list_reminders": lambda a: system.list_reminders(
        a.get("list_name", "Reminders"), bool(a.get("include_completed", False))
    ),
    "chrome_list_tabs": lambda a: chrome.list_tabs(),
    "chrome_new_tab": lambda a: chrome.new_tab(a["url"]),
    "chrome_switch_tab": lambda a: chrome.switch_to_tab(a["query"]),
    "chrome_close_tab": lambda a: chrome.close_tab(a["query"]),
    "chrome_current_tab": lambda a: chrome.get_current_tab(),
    "chrome_read_page": lambda a: chrome.read_current_page(),
    "chrome_google_search": lambda a: chrome.google_search(a["query"]),
    "chrome_type": lambda a: chrome.type_text(a["text"], bool(a.get("press_enter", False))),
    "chrome_read_gmail": lambda a: chrome.read_gmail_inbox(),
    "send_whatsapp": lambda a: chrome.send_whatsapp(a.get("phone_or_name") or a.get("phone", ""), a["message"]),
    "analyze_file": lambda a: analyze.extract_file_text(a["path"]),
    "analyze_youtube": lambda a: analyze.youtube_transcript(a["url"]),
    "show_chart": lambda a: chart.show_chart(
        a["chart_type"], a["labels"], a["values"], a.get("title", "")
    ),
}


def dispatch(name: str, args: dict) -> str:
    fn = _DISPATCH.get(name)
    if not fn:
        return f"Unknown tool: {name}"
    try:
        return str(fn(args or {}))
    except Exception as e:
        return f"Error running {name}: {e}"
