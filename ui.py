"""Jarvis HUD — clean Instagram-worthy design: concentric warped dot rings, opaque dark bg."""
import math
import queue
import time
import tkinter as tk

_cmd_q: "queue.Queue[tuple]" = queue.Queue()
_root: tk.Tk | None = None
_canvas: tk.Canvas | None = None
_title_var: tk.StringVar | None = None
_sub_var: tk.StringVar | None = None
_chart_label: "tk.Label | None" = None
_chart_image = None

W, H = 760, 640
CX, CY = W // 2, 260
BG = "#050915"  # deep navy, fully opaque

# state -> (dot color, speed, intensity, petals)
STATE_STYLE = {
    "idle":      ("#6a9cd8", 0.35, 0.7, 6),
    "listening": ("#ffffff", 1.0,  1.0, 6),
    "thinking":  ("#c8a8ff", 0.7,  0.9, 7),
    "speaking":  ("#a8d8ff", 0.85, 1.0, 5),
    "error":     ("#ff9aa2", 0.5,  0.8, 6),
}
_state = "idle"
_t0 = time.time()


def _mix(a: str, b: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    ar, ag, ab = int(a[1:3], 16), int(a[3:5], 16), int(a[5:7], 16)
    br, bg, bb = int(b[1:3], 16), int(b[3:5], 16), int(b[5:7], 16)
    return f"#{int(ar + (br - ar) * t):02x}{int(ag + (bg - ag) * t):02x}{int(ab + (bb - ab) * t):02x}"


def _dim(color: str, t: float) -> str:
    return _mix(BG, color, t)


def _draw():
    if not _canvas:
        return
    _canvas.delete("fg")
    color, speed, intensity, petals = STATE_STYLE.get(_state, STATE_STYLE["idle"])
    t = (time.time() - _t0) * speed

    # 8 concentric warped rings of dots
    ring_radii = [48, 66, 84, 104, 126, 150, 176, 204]
    for ri, base_r in enumerate(ring_radii):
        ring_phase = t * (0.5 + ri * 0.06) + ri * 0.45
        amp = base_r * (0.04 + 0.08 * (ri / len(ring_radii))) * intensity

        n_dots = int(30 + base_r * 0.55)
        for i in range(n_dots):
            theta = (i / n_dots) * math.tau
            r = base_r + math.sin(petals * theta + ring_phase) * amp
            r += math.sin(theta * 11 + t * 1.8 + ri) * 0.9 * intensity
            x = CX + math.cos(theta) * r
            y = CY + math.sin(theta) * r

            base_bright = 0.3 + 0.6 * (ri / len(ring_radii))
            travel = 0.5 + 0.5 * math.sin(theta * 3 - t * 1.3 + ri * 0.7)
            bright = base_bright * (0.55 + 0.45 * travel) * intensity
            size = 0.9 + 1.0 * (ri / len(ring_radii)) * (0.4 + 0.6 * travel)
            col = _dim(color, bright)
            _canvas.create_oval(x - size, y - size, x + size, y + size,
                                fill=col, outline="", tags="fg")

    # Hollow dark center with a thin ring outline
    core_r = 34 + math.sin(t * 1.5) * 1.5
    _canvas.create_oval(CX - core_r, CY - core_r, CX + core_r, CY + core_r,
                        outline=_dim(color, 0.6), width=1.5, tags="fg")
    # Bright center dot
    cr = 2.5 + math.sin(t * 4) * 1
    _canvas.create_oval(CX - cr, CY - cr, CX + cr, CY + cr,
                        fill="#ffffff", outline="", tags="fg")

    _root.after(30, _draw)


def _apply(cmd, arg):
    global _state
    if cmd == "show":
        _root.deiconify(); _root.lift(); _root.attributes("-topmost", True)
    elif cmd == "hide":
        _root.withdraw()
    elif cmd == "status":
        _title_var.set(arg)
    elif cmd == "text":
        # Keep full text, just flatten newlines so the wraplength label handles it
        full = " ".join((arg or "").strip().split())
        _sub_var.set(full)
    elif cmd == "state":
        _state = arg
    elif cmd == "chart":
        _load_chart(arg)
    elif cmd == "clear_chart":
        _chart_label.configure(image="")
        _chart_label.image = None
    elif cmd == "quit":
        _root.destroy()


def _load_chart(path: str):
    global _chart_image
    try:
        _chart_image = tk.PhotoImage(file=path)
        _chart_label.configure(image=_chart_image)
        _chart_label.image = _chart_image
    except Exception as e:
        print(f"[ui] chart load error: {e}")


def _pump():
    try:
        while True:
            cmd, arg = _cmd_q.get_nowait()
            _apply(cmd, arg)
    except queue.Empty:
        pass
    if _root:
        _root.after(40, _pump)


def show():          _cmd_q.put(("show", None))
def hide():          _cmd_q.put(("hide", None))
def set_status(s):   _cmd_q.put(("status", s))
def set_text(s):     _cmd_q.put(("text", s))
def set_state(s):    _cmd_q.put(("state", s))
def show_chart(path): _cmd_q.put(("chart", path))
def clear_chart():   _cmd_q.put(("clear_chart", None))
def quit_ui():       _cmd_q.put(("quit", None))


def run_mainloop():
    global _root, _canvas, _title_var, _sub_var, _chart_label
    _root = tk.Tk()
    _root.title("J.A.R.V.I.S")
    _root.geometry(f"{W}x{H}+260+80")
    _root.configure(bg=BG)
    _root.attributes("-topmost", True)
    # Fully opaque — no desktop bleed-through
    try:
        _root.attributes("-alpha", 1.0)
    except Exception:
        pass

    _canvas = tk.Canvas(_root, width=W, height=500, bg=BG, highlightthickness=0)
    _canvas.pack()

    _title_var = tk.StringVar(value="Idle")
    _sub_var = tk.StringVar(value="Activate with \"Hey Jarvis\"")

    tk.Label(
        _root, textvariable=_title_var, fg="#ffffff", bg=BG,
        font=("Helvetica Neue", 22, "bold"),
    ).pack(pady=(6, 2))
    tk.Label(
        _root, textvariable=_sub_var, fg="#8ac8ff", bg=BG,
        font=("Helvetica Neue", 12), wraplength=W - 80, justify="center",
    ).pack(pady=(0, 10))

    _chart_label = tk.Label(_root, bg=BG)
    _chart_label.pack(pady=(0, 8))

    _root.withdraw()
    _root.after(50, _pump)
    _root.after(50, _draw)
    _root.mainloop()
