"""Claude brain with tool-use loop and session conversation history."""
import logging
from anthropic import Anthropic

import config
import tools

log = logging.getLogger(__name__)


class Brain:
    def __init__(self):
        if not config.ANTHROPIC_API_KEY:
            raise RuntimeError("ANTHROPIC_API_KEY not set in environment")
        self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.history: list[dict] = []

    def _trim_history(self) -> None:
        """Keep history bounded. Never split a user→assistant→tool_result chain."""
        max_msgs = config.HISTORY_MAX_TURNS * 2
        if len(self.history) <= max_msgs:
            return
        # Drop from the front, but ensure we start on a 'user' message with text
        # (not a tool_result continuation).
        trimmed = self.history[-max_msgs:]
        while trimmed and trimmed[0]["role"] != "user":
            trimmed = trimmed[1:]
        # Also skip tool_result-only user messages at the head
        while trimmed and isinstance(trimmed[0]["content"], list) and all(
            isinstance(b, dict) and b.get("type") == "tool_result" for b in trimmed[0]["content"]
        ):
            trimmed = trimmed[1:]
        self.history = trimmed

    def ask(self, user_text: str) -> str:
        """Send user text to Claude, run any tool calls, return final assistant text."""
        self.history.append({"role": "user", "content": user_text})
        self._trim_history()

        while True:
            resp = self.client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=config.CLAUDE_MAX_TOKENS,
                system=config.SYSTEM_PROMPT,
                tools=tools.TOOLS,
                messages=self.history,
                timeout=30,
            )

            # Convert SDK blocks to plain dicts so history is serializable
            assistant_content = [b.model_dump() for b in resp.content]
            self.history.append({"role": "assistant", "content": assistant_content})

            if resp.stop_reason == "tool_use":
                tool_results = []
                for block in resp.content:
                    if block.type == "tool_use":
                        log.info("Tool call: %s(%s)", block.name, block.input)
                        result = tools.dispatch(block.name, block.input or {})
                        log.info("Tool result: %s", (result or "")[:200])
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result or "(empty)",
                        })
                self.history.append({"role": "user", "content": tool_results})
                continue

            # Done — extract final text
            text_parts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
            return "\n".join(text_parts).strip() or "(no reply)"
