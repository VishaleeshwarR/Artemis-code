"""Process manager for long-running background processes."""
import subprocess
import threading
import time

RUNNING_PROCESSES = {}


def start_process(command, cwd):
    """Start a background process and return its PID."""
    process = subprocess.Popen(
        command,
        shell=True,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    pid = process.pid
    RUNNING_PROCESSES[pid] = {
        "process": process,
        "stdout_lines": [],
        "stderr_lines": [],
        "started_at": time.time()
    }

    # Start background threads to drain stdout/stderr so the pipe doesn't block
    def _drain(stream, target_list):
        try:
            for line in stream:
                target_list.append(line)
        except Exception:
            pass

    threading.Thread(target=_drain, args=(process.stdout, RUNNING_PROCESSES[pid]["stdout_lines"]), daemon=True).start()
    threading.Thread(target=_drain, args=(process.stderr, RUNNING_PROCESSES[pid]["stderr_lines"]), daemon=True).start()

    return {"pid": pid, "status": "running"}


def read_process(pid):
    """Read current output from a running process."""
    entry = RUNNING_PROCESSES.get(pid)

    if not entry:
        return {"error": f"Process {pid} not found. It may have already been cleaned up. Use start_process to restart."}

    process = entry["process"]

    # Brief wait to let output accumulate
    time.sleep(1.5)

    stdout = "".join(entry["stdout_lines"])
    stderr = "".join(entry["stderr_lines"])

    if process.poll() is None:
        # Still running
        return {
            "status": "running",
            "pid": pid,
            "stdout": stdout[-1500:] if len(stdout) > 1500 else stdout,
            "stderr": stderr[-500:] if len(stderr) > 500 else stderr,
            "note": "Process is still running. If it's a dev server, it is ready. Proceed to complete_task."
        }
    else:
        # Process has exited
        return {
            "status": "completed" if process.returncode == 0 else "failed",
            "returncode": process.returncode,
            "stdout": stdout[-1500:] if len(stdout) > 1500 else stdout,
            "stderr": stderr[-500:] if len(stderr) > 500 else stderr,
        }


def stop_process(pid):
    """Kill a background process."""
    entry = RUNNING_PROCESSES.get(pid)

    if not entry:
        return {"error": f"Process {pid} not found."}

    try:
        entry["process"].kill()
        del RUNNING_PROCESSES[pid]
        return {"status": "stopped", "pid": pid}
    except Exception as e:
        return {"error": str(e)}
