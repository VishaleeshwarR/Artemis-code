"""
Conversation manager for multi-turn chat with Ollama /api/chat.
Handles message history, context windowing, and token budgeting.
"""


class Conversation:
    """Manages a list of chat messages with smart context windowing."""

    def __init__(self, system_prompt, max_tokens=6000):
        self.system_prompt = system_prompt
        self.max_tokens = max_tokens
        self.messages = []  # list of {"role": str, "content": str}
        self._pinned_count = 0  # number of messages to always keep after system

    def add_user(self, content):
        """Add a user message."""
        self.messages.append({"role": "user", "content": content})

    def add_assistant(self, content):
        """Add an assistant message."""
        self.messages.append({"role": "assistant", "content": content})

    def pin_initial_messages(self, count=1):
        """Mark the first N messages as pinned (never dropped during windowing)."""
        self._pinned_count = count

    def to_messages(self):
        """Build the message list for Ollama /api/chat with smart windowing.

        Always includes:
        1. System prompt (first)
        2. Pinned messages (task description, plan)
        3. As many recent messages as fit in the token budget
        """
        system_msg = {"role": "system", "content": self.system_prompt}
        system_tokens = self._estimate_tokens(self.system_prompt)

        # Separate pinned and recent messages
        pinned = self.messages[:self._pinned_count]
        recent = self.messages[self._pinned_count:]

        pinned_tokens = sum(self._estimate_tokens(m["content"]) for m in pinned)
        budget = self.max_tokens - system_tokens - pinned_tokens - 200  # reserve

        if budget <= 0:
            # Even pinned messages exceed budget, just send system + last few
            return [system_msg] + self.messages[-4:]

        # Fill from the end with as many recent messages as fit
        selected = []
        used = 0
        for msg in reversed(recent):
            msg_tokens = self._estimate_tokens(msg["content"])
            if used + msg_tokens > budget:
                break
            selected.insert(0, msg)
            used += msg_tokens

        return [system_msg] + pinned + selected

    def estimate_total_tokens(self):
        """Estimate total tokens in all messages."""
        total = self._estimate_tokens(self.system_prompt)
        for msg in self.messages:
            total += self._estimate_tokens(msg["content"])
        return total

    def get_history_text(self):
        """Return all messages as formatted text (for summarization)."""
        lines = []
        for msg in self.messages:
            role = msg["role"].upper()
            lines.append(f"[{role}]: {msg['content']}")
        return "\n\n".join(lines)

    def clear(self):
        """Reset messages but keep system prompt."""
        self.messages.clear()
        self._pinned_count = 0

    def message_count(self):
        """Return number of messages."""
        return len(self.messages)

    @staticmethod
    def _estimate_tokens(text):
        """Approximate token count (roughly 1 token per 4 chars)."""
        return len(text) // 4 if text else 0
