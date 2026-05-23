"""
Error tracker that prevents infinite retry loops.
Classifies errors and provides recovery hints.
"""
import hashlib


class ErrorTracker:
    """Track errors and prevent the agent from retrying the same failure."""

    MAX_RETRIES_PER_ERROR = 3
    MAX_CONSECUTIVE_FAILURES = 5

    def __init__(self):
        self.error_counts = {}  # hash -> count
        self.consecutive_failures = 0
        self.last_errors = []  # recent error summaries

    def _error_hash(self, command, error_msg):
        """Create a dedup hash from command + first line of error."""
        first_line = error_msg.strip().split("\n")[0][:100] if error_msg else ""
        key = f"{command}::{first_line}"
        return hashlib.md5(key.encode()).hexdigest()[:10]

    def record_error(self, command, error_msg):
        """Record an error and return recovery advice.

        Returns:
            dict with keys:
                action: 'retry' | 'change_approach' | 'ask_user'
                hint: str - recovery suggestion
                retries: int - how many times this exact error has occurred
        """
        self.consecutive_failures += 1
        eh = self._error_hash(command, error_msg)
        self.error_counts[eh] = self.error_counts.get(eh, 0) + 1
        count = self.error_counts[eh]

        self.last_errors.append({
            "command": command[:100],
            "error": error_msg[:200],
            "count": count
        })
        if len(self.last_errors) > 10:
            self.last_errors = self.last_errors[-10:]

        # Decide action
        if self.consecutive_failures >= self.MAX_CONSECUTIVE_FAILURES:
            return {
                "action": "ask_user",
                "hint": (
                    f"Agent has failed {self.consecutive_failures} times in a row. "
                    "Stopping to ask for user guidance."
                ),
                "retries": count
            }

        error_type = self.classify_error(error_msg)
        recovery = self.get_recovery_hint(error_type, command)

        if count >= self.MAX_RETRIES_PER_ERROR:
            return {
                "action": "change_approach",
                "hint": (
                    f"This exact error has occurred {count} times. "
                    "You MUST try a completely DIFFERENT approach. "
                    "Do NOT retry the same command. "
                    f"Error type: {error_type}. {recovery}"
                ),
                "retries": count
            }

        return {
            "action": "retry",
            "hint": f"Error type: {error_type}. {recovery}",
            "retries": count
        }

    def record_success(self):
        """Reset consecutive failure counter on success."""
        self.consecutive_failures = 0

    def classify_error(self, error_msg):
        """Classify error into a category."""
        msg = error_msg.lower() if error_msg else ""

        if any(p in msg for p in ["not found", "no such file", "cannot find the path",
                                   "does not exist", "enoent"]):
            return "PATH_NOT_FOUND"
        if any(p in msg for p in ["not recognized", "command not found",
                                   "is not a command", "'npm' is not"]):
            return "COMMAND_NOT_FOUND"
        if any(p in msg for p in ["permission denied", "access denied", "eperm"]):
            return "PERMISSION_DENIED"
        if any(p in msg for p in ["timed out", "timeout"]):
            return "TIMEOUT"
        if any(p in msg for p in ["econnrefused", "network", "fetch failed",
                                   "getaddrinfo", "enotfound"]):
            return "NETWORK_ERROR"
        if any(p in msg for p in ["syntaxerror", "unexpected token",
                                   "parsing error", "invalid syntax"]):
            return "SYNTAX_ERROR"
        if any(p in msg for p in ["module not found", "cannot find module",
                                   "no module named", "modulenotfounderror"]):
            return "MODULE_NOT_FOUND"
        return "UNKNOWN"

    def get_recovery_hint(self, error_type, command=""):
        """Return specific recovery suggestion based on error type."""
        hints = {
            "PATH_NOT_FOUND": (
                "Directory or file does not exist. "
                "Use list_files to check what exists. "
                "Do NOT use 'cd' — use relative paths directly."
            ),
            "COMMAND_NOT_FOUND": (
                "The command is not installed or not in PATH. "
                "Try: 1) Check spelling, 2) Install it with npm/pip, "
                "3) Use 'npx' for npm packages."
            ),
            "PERMISSION_DENIED": (
                "Permission denied. Try a different path or "
                "check if the file is locked by another process."
            ),
            "TIMEOUT": (
                "Command took too long. For servers/watchers, "
                "use start_process instead of run_command."
            ),
            "NETWORK_ERROR": (
                "Network error. Check internet connection. "
                "If installing packages, try again in a moment."
            ),
            "SYNTAX_ERROR": (
                "Code has a syntax error. Use read_file to check "
                "the file content and fix the syntax."
            ),
            "MODULE_NOT_FOUND": (
                "Missing dependency. Install it first with "
                "run_command (npm install X) or install_package."
            ),
            "UNKNOWN": (
                "Read the error message carefully and try "
                "a different approach."
            ),
        }
        return hints.get(error_type, hints["UNKNOWN"])

    def reset(self):
        """Full reset."""
        self.error_counts.clear()
        self.consecutive_failures = 0
        self.last_errors.clear()
