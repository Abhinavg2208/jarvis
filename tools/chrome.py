"""Google Chrome control via AppleScript.

NOTE: For read_current_page / run_js you must enable
  Chrome → View → Developer → Allow JavaScript from Apple Events
(once per install).
"""
import subprocess


def _osa(script: str) -> str:
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return (r.stdout or r.stderr).strip()


def _activate() -> None:
    _osa('tell application "Google Chrome" to activate')


def list_tabs() -> str:
    script = '''
    set out to ""
    tell application "Google Chrome"
        set wIndex to 0
        repeat with w in windows
            set wIndex to wIndex + 1
            set tIndex to 0
            repeat with t in tabs of w
                set tIndex to tIndex + 1
                set out to out & wIndex & "." & tIndex & " | " & (title of t) & " | " & (URL of t) & linefeed
            end repeat
        end repeat
    end tell
    return out
    '''
    return _osa(script) or "(no tabs)"


def new_tab(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    _activate()
    script = f'''
    tell application "Google Chrome"
        if (count of windows) = 0 then make new window
        tell front window to make new tab with properties {{URL:"{url}"}}
    end tell
    '''
    _osa(script)
    return f"Opened new tab: {url}"


def switch_to_tab(query: str) -> str:
    """Switch to the first tab whose title or URL contains `query` (case-insensitive)."""
    _activate()
    q = query.replace('"', '\\"')
    script = f'''
    ignoring case
        tell application "Google Chrome"
            set wIndex to 0
            repeat with w in windows
                set wIndex to wIndex + 1
                set tIndex to 0
                repeat with t in tabs of w
                    set tIndex to tIndex + 1
                    if ((title of t) as string contains "{q}") or ((URL of t) as string contains "{q}") then
                        set index of w to 1
                        set active tab index of w to tIndex
                        activate
                        return "Switched to: " & (title of t)
                    end if
                end repeat
            end repeat
        end tell
    end ignoring
    return "No tab matched"
    '''
    return _osa(script)


def close_tab(query: str) -> str:
    _activate()
    q = query.replace('"', '\\"')
    script = f'''
    ignoring case
        tell application "Google Chrome"
            repeat with w in windows
                set tIndex to 0
                repeat with t in tabs of w
                    set tIndex to tIndex + 1
                    if ((title of t) as string contains "{q}") or ((URL of t) as string contains "{q}") then
                        set theTitle to title of t
                        close t
                        return "Closed: " & theTitle
                    end if
                end repeat
            end repeat
        end tell
    end ignoring
    return "No tab matched"
    '''
    return _osa(script)


def get_current_tab() -> str:
    script = '''
    tell application "Google Chrome"
        set t to active tab of front window
        return (title of t) & " | " & (URL of t)
    end tell
    '''
    return _osa(script)


def read_current_page() -> str:
    """Return visible text of the active tab (requires 'Allow JS from Apple Events')."""
    js = "document.body.innerText"
    script = f'''
    tell application "Google Chrome"
        tell active tab of front window
            execute javascript "{js}"
        end tell
    end tell
    '''
    out = _osa(script)
    return (out or "(empty)")[:6000]


def type_text(text: str, press_enter: bool = False) -> str:
    """Fill the main input on the active Chrome tab via JavaScript injection.
    Works on claude.ai, chatgpt.com, google.com search box, generic textareas, etc."""
    _activate()
    # Wait for the page to finish loading / render the input
    subprocess.run(["sleep", "2.5"])

    # Escape for JS string literal
    safe = text.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")
    # Also escape for embedding inside an AppleScript double-quoted string
    js = (
        "(function(){"
        f"const t='{safe}';"
        "const sels=['div[contenteditable=\"true\"]','textarea','input[type=\"text\"]','input[type=\"search\"]'];"
        "let el=null;"
        "for(const s of sels){const e=document.querySelector(s);if(e){el=e;break;}}"
        "if(!el)return 'NO_INPUT_FOUND';"
        "el.focus();"
        "if(el.tagName==='TEXTAREA'||el.tagName==='INPUT'){"
        "  const setter=Object.getOwnPropertyDescriptor(window[el.tagName==='TEXTAREA'?'HTMLTextAreaElement':'HTMLInputElement'].prototype,'value').set;"
        "  setter.call(el,t);"
        "  el.dispatchEvent(new Event('input',{bubbles:true}));"
        "}else{"
        "  el.innerText=t;"
        "  el.dispatchEvent(new InputEvent('input',{bubbles:true,data:t}));"
        "}"
        f"{'setTimeout(()=>{const btn=document.querySelector(\"button[aria-label*=\\\"end\\\" i],button[type=\\\"submit\\\"],button[data-testid*=\\\"send\\\"]\");if(btn){btn.click();}else{el.dispatchEvent(new KeyboardEvent(\"keydown\",{key:\"Enter\",code:\"Enter\",keyCode:13,which:13,bubbles:true}));}},250);' if press_enter else ''}"
        "return 'OK';"
        "})()"
    )
    # AppleScript-safe double-quote escaping
    js_escaped = js.replace("\\", "\\\\").replace('"', '\\"')
    script = f'''
    tell application "Google Chrome"
        tell active tab of front window
            execute javascript "{js_escaped}"
        end tell
    end tell
    '''
    out = _osa(script)
    return f"Typed {len(text)} chars → {out}" + (" (+ enter)" if press_enter else "")


def google_search(query: str) -> str:
    """Open a new Chrome tab with a live Google search for the query."""
    from urllib.parse import quote_plus
    url = f"https://www.google.com/search?q={quote_plus(query)}"
    return new_tab(url)


def send_whatsapp(phone_or_name: str, message: str) -> str:
    """Send a WhatsApp message via the native WhatsApp Desktop app.
    Accepts either a phone number (digits + country code) or a contact name from config.CONTACTS."""
    import config
    from urllib.parse import quote

    key = phone_or_name.strip().lower()
    # If it's a known contact name, resolve to phone
    if key in config.CONTACTS:
        phone_digits = config.CONTACTS[key]
    else:
        phone_digits = "".join(c for c in phone_or_name if c.isdigit())

    if not phone_digits:
        known = ", ".join(config.CONTACTS.keys()) or "(none configured)"
        return (f"'{phone_or_name}' is not a known contact and not a valid number. "
                f"Known contacts: {known}. Add contacts in config.py CONTACTS dict, or provide a phone number with country code.")

    url = f"whatsapp://send?phone={phone_digits}&text={quote(message)}"
    subprocess.run(["open", url])
    # Give WhatsApp a moment to activate the chat and pre-fill the message
    subprocess.run(["sleep", "3"])
    # Activate the WhatsApp app so the keystroke goes to the right window
    _osa('tell application "WhatsApp" to activate')
    subprocess.run(["sleep", "0.6"])
    # Press Return to send (requires Accessibility permission for Terminal/Python)
    _osa('tell application "System Events" to key code 36')
    return f"WhatsApp message sent to {phone_digits}"


def open_gmail() -> str:
    """Open Gmail (switch to existing tab if present, else open new)."""
    existing = switch_to_tab("mail.google.com")
    if "Switched" in existing:
        return existing
    return new_tab("https://mail.google.com")


def read_gmail_inbox() -> str:
    """Open Gmail and read the visible subject/sender snippets from the inbox."""
    open_gmail()
    # give the page a moment to render
    subprocess.run(["sleep", "2"])
    js = (
        "Array.from(document.querySelectorAll('tr.zA'))"
        ".slice(0,10)"
        ".map(r=>{"
        "const from=r.querySelector('.yW span')?.innerText||'';"
        "const subj=r.querySelector('.y6 span')?.innerText||'';"
        "const snip=r.querySelector('.y2')?.innerText||'';"
        "return from+' — '+subj+' — '+snip;"
        "}).join('\\n')"
    )
    script = f'''
    tell application "Google Chrome"
        tell active tab of front window
            execute javascript "{js}"
        end tell
    end tell
    '''
    out = _osa(script)
    return out or "(no messages visible — make sure you're signed in to Gmail)"
