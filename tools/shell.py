"""Safe-ish shell command execution with a deny-list."""
import subprocess
import config


def run_command(command: str) -> str:
    low = command.lower()
    for bad in config.SHELL_DANGEROUS:
        if bad in low:
            return f"Refused: command contains blocked pattern '{bad}'"
    try:
        r = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30
        )
        out = (r.stdout or "").strip()
        err = (r.stderr or "").strip()
        parts = []
        if out:
            parts.append(f"stdout:\n{out}")
        if err:
            parts.append(f"stderr:\n{err}")
        parts.append(f"exit={r.returncode}")
        return "\n".join(parts)[:4000]
    except subprocess.TimeoutExpired:
        return "Command timed out after 30s"
