"""Session persistence manager for saving and loading agent chat history."""
import os
import json
import time

SESSIONS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "sessions"
)


class SessionManager:
    """Manages chat session JSON files in the sessions directory."""

    def __init__(self, sessions_dir=SESSIONS_DIR):
        self.sessions_dir = sessions_dir
        os.makedirs(self.sessions_dir, exist_ok=True)

    def save_session(self, session_id, data):
        """Save a session dict to a JSON file."""
        path = os.path.join(self.sessions_dir, f"{session_id}.json")
        payload = {
            "session_id": session_id,
            "updated_at": time.time(),
            "data": data
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    def load_session(self, session_id):
        """Load a session file by ID."""
        path = os.path.join(self.sessions_dir, f"{session_id}.json")
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

    def list_sessions(self):
        """List all active session summaries."""
        sessions = []
        for fn in os.listdir(self.sessions_dir):
            if fn.endswith(".json"):
                path = os.path.join(self.sessions_dir, fn)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    sessions.append({
                        "id": data.get("session_id", fn[:-5]),
                        "updated_at": data.get("updated_at", 0),
                        "project": data.get("data", {}).get("project_name", "unknown")
                    })
                except (json.JSONDecodeError, IOError):
                    continue
        sessions.sort(key=lambda x: x["updated_at"], reverse=True)
        return sessions

    def get_latest_session(self):
        """Get the most recently updated session."""
        sessions = self.list_sessions()
        if sessions:
            return self.load_session(sessions[0]["id"])
        return None
