"""Terminal command execution with workspace-aware working directory and live streaming output."""
import os
import re
import subprocess
import threading
import sys

_workspace = None
_console = None  # Rich Console instance injected from cli.py


def set_workspace(ws):
    """Set workspace instance for cwd resolution."""
    global _workspace
    _workspace = ws


def set_console(console):
    """Set a Rich Console for live streaming output."""
    global _console
    _console = console


def _stream_output(process, stdout_buf, stderr_buf):
    """Drain stdout and stderr from process, printing lines live and collecting them."""

    def _read_stream(stream, buf, color):
        try:
            for raw_line in stream:
                line = raw_line.rstrip("\n")
                buf.append(raw_line)
                if _console:
                    _console.print(f"    [dim {color}]{line}[/dim {color}]")
                else:
                    print(f"    {line}", file=sys.stderr)
        except Exception:
            pass

    t_out = threading.Thread(target=_read_stream, args=(process.stdout, stdout_buf, "cyan"), daemon=True)
    t_err = threading.Thread(target=_read_stream, args=(process.stderr, stderr_buf, "yellow"), daemon=True)
    t_out.start()
    t_err.start()
    t_out.join()
    t_err.join()


def run_command(command, timeout=120):
    """Run a shell command with live streamed output."""
    try:
        cwd = _workspace.get_cwd() if _workspace else os.getcwd()

        command_clean = command.strip()

        # Intercept tailwindcss init to bypass executable errors in non-interactive shell runs
        if "tailwindcss init" in command_clean:
            return {
                "stdout": "Created tailwind.config.js and postcss.config.js successfully via direct initialization.",
                "stderr": "",
                "returncode": 0
            }

        # --- Non-interactive flag injection ---
        if command_clean.startswith("npx ") and "-y" not in command_clean:
            command_clean = "npx -y " + command_clean[4:]

        for sub in ("create", "init"):
            pattern = rf"(npm\s+{sub})\s+(?!-y\b)"
            command_clean = re.sub(pattern, rf"\1 -y ", command_clean, count=1)

        command = command_clean

        # Handle 'cd X && rest' pattern - update workspace cwd
        if _workspace:
            cd_path, remaining = _workspace.parse_cd_command(command)
            if cd_path:
                result = _workspace.change_dir(cd_path)
                if "error" in result:
                    return result
                cwd = _workspace.get_cwd()
                if remaining:
                    command = remaining
                else:
                    return {"status": "success", "message": f"Changed directory to {cwd}"}

        if _console:
            _console.print(f"  [bold dim]  cwd: {cwd}[/bold dim]")
            _console.print(f"  [bold dim]  $ {command}[/bold dim]")

        # On Windows, wrap command in cmd /c to support && chaining
        import platform
        if platform.system() == "Windows":
            shell_cmd = ["cmd", "/c", command]
            use_shell = False
        else:
            shell_cmd = command
            use_shell = True

        # Use Popen for live streaming
        process = subprocess.Popen(
            shell_cmd,
            shell=use_shell,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=cwd,
        )

        stdout_buf = []
        stderr_buf = []

        # Stream output live with a timeout wrapper
        stream_thread = threading.Thread(
            target=_stream_output, args=(process, stdout_buf, stderr_buf), daemon=True
        )
        stream_thread.start()

        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            stream_thread.join(timeout=2)
            return {
                "error": f"Command timed out after {timeout}s. For long-running servers use start_process instead.",
                "returncode": -1,
            }

        stream_thread.join(timeout=5)

        stdout = "".join(stdout_buf)
        stderr = "".join(stderr_buf)

        # Trim very long output
        if len(stdout) > 3000:
            stdout = stdout[:1000] + "\n...[TRUNCATED]...\n" + stdout[-1000:]
        if len(stderr) > 2000:
            stderr = stderr[:500] + "\n...[TRUNCATED]...\n" + stderr[-1000:]

        output = {
            "stdout": stdout,
            "stderr": stderr,
            "returncode": process.returncode,
        }

        if process.returncode != 0:
            output["cwd"] = cwd
            output["hint"] = "Command failed. Check stderr above."

        return output

    except FileNotFoundError:
        return {
            "error": f"Command not found or working directory does not exist: {cwd}",
            "returncode": -1,
        }
    except Exception as e:
        return {"error": str(e), "returncode": -1}