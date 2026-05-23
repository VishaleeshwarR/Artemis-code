"""Background process tools with dynamic workspace directory fetching."""
from agent.runtime.process_manager import (
    start_process,
    read_process,
    stop_process
)

_workspace = None


def set_workspace(ws):
    global _workspace
    _workspace = ws


def start_background_process(command):
    """Start a long-running background process (e.g. server)."""
    import os
    cwd = _workspace.get_cwd() if _workspace else os.getcwd()
    return start_process(command, cwd)


def read_background_process(pid):
    """Read output from a running background process."""
    try:
        pid_int = int(pid)
    except (ValueError, TypeError):
        return {"error": f"Invalid process PID: {pid}"}
    return read_process(pid_int)


def stop_background_process(pid):
    """Stop a running background process."""
    try:
        pid_int = int(pid)
    except (ValueError, TypeError):
        return {"error": f"Invalid process PID: {pid}"}
    return stop_process(pid_int)