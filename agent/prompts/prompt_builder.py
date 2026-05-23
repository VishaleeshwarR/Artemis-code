"""Helper functions to format user prompt messages for tool results and errors."""


def build_tool_result_message(tool_name, args, result, error_hint=None):
    """Format the outcome of a tool execution into a user message."""
    msg = f"TOOL COMPLETED: {tool_name}\n"

    # Display short overview of args instead of entire payloads
    if tool_name == "write_file":
        msg += f"  path: {args.get('path', '?')}\n"
        content = args.get("content", "")
        msg += f"  content: ({len(content)} characters written)\n"
    elif tool_name == "run_command":
        msg += f"  command: {args.get('command', '?')}\n"
    else:
        for k, v in args.items():
            val = str(v)
            if len(val) > 120:
                val = val[:120] + "..."
            msg += f"  {k}: {val}\n"

    msg += f"\nRESULT:\n{_format_result(result)}\n"

    if error_hint:
        msg += f"\nRECOVERY SUGGESTION: {error_hint}\n"

    msg += "\nWhat is your next step? Respond with a JSON tool call."
    return msg


def build_error_recovery_message(error_type, command, error_msg, attempt):
    """Format error details and loop warnings into a user message."""
    msg = f"TOOL ERROR OCCURRED (Attempt {attempt}):\n"
    msg += f"  Command: {command}\n"
    msg += f"  Type: {error_type}\n"
    msg += f"  Details: {error_msg[:600]}\n\n"

    if attempt >= 3:
        msg += (
            "CRITICAL: You have retried this approach 3 times. "
            "You MUST change your strategy. Do NOT run this command again. "
            "Use search_files, read_file, or list_files to diagnose first.\n"
        )

    msg += "Propose an alternative strategy or tool call in valid JSON."
    return msg


def build_files_update_message(files):
    """Summarize the current file list to keep the agent updated."""
    if not files:
        return "Workspace is currently empty."
    return f"CURRENT WORKSPACE FILES: {', '.join(files[:60])}"


def _format_result(result):
    """Limit the print length of results to avoid context bloat."""
    res_str = str(result)
    if len(res_str) > 1800:
        return res_str[:800] + "\n...[TRUNCATED OUTPUT]...\n" + res_str[-800:]
    return res_str
