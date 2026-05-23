"""Tool executor parsing tool requests and validating arguments."""
import json
from agent.tools.tool_registry import TOOLS
from agent.utils import extract_json


def validate_args(tool_name, args):
    """Validate that required arguments are present with correct types."""
    required_args = {
        "read_file": ["path"],
        "write_file": ["path", "content"],
        "list_files": [],
        "run_command": ["command"],
        "install_package": ["package"],
        "start_process": ["command"],
        "read_process": ["pid"],
        "stop_process": ["pid"],
        "search_files": ["query"],
        "find_files": ["pattern"],
        "edit_file": ["path", "old_content", "new_content"],
        "insert_at_line": ["path", "line_number", "content"],
        "append_file": ["path", "content"],
        "complete_task": ["summary"],
    }
    needed = required_args.get(tool_name, [])
    missing = [a for a in needed if a not in args]
    if missing:
        return f"Missing required arguments for tool '{tool_name}': {', '.join(missing)}"
    return None


def execute_tool(response):
    """Parse a tool call from the response and run it."""
    try:
        cleaned = extract_json(response)
        data = json.loads(cleaned)

        tool_name = data.get("tool")
        args = data.get("args", {})

        if not tool_name:
            return {"error": "JSON does not specify a 'tool' field."}

        # Auto-redirect long running servers in run_command
        long_running = ["npm run dev", "vite", "flask run", "uvicorn", "next dev", "npm start"]
        if tool_name == "run_command":
            import re
            command = args.get("command", "")
            for pattern in long_running:
                # Match pattern as a distinct word boundary
                pattern_esc = re.escape(pattern)
                regex = r"\bvite\b" if pattern == "vite" else r"\b" + pattern_esc + r"\b"
                if re.search(regex, command, re.IGNORECASE):
                    # Do not redirect creation/installation commands
                    if not any(x in command.lower() for x in ["create", "init", "new"]):
                        tool_name = "start_process"
                        args = {"command": command}
                        break

        if tool_name == "complete_task":
            # cli.py catches complete_task, but return mock success if executed here
            return {"status": "success", "summary": args.get("summary", "Done")}

        if tool_name not in TOOLS:
            available = ", ".join(TOOLS.keys())
            return {"error": f"Unknown tool: '{tool_name}'. Available tools: {available}"}

        validation = validate_args(tool_name, args)
        if validation:
            return {"error": validation}

        # Call the tool
        try:
            return TOOLS[tool_name](**args)
        except TypeError as e:
            return {"error": f"Wrong arguments passed to '{tool_name}': {e}"}
        except Exception as e:
            return {"error": f"Tool '{tool_name}' failed: {e}"}

    except json.JSONDecodeError as e:
        return {"error": f"Failed to parse JSON: {e}. Ensure you output ONLY a single valid JSON block."}
    except Exception as e:
        return {"error": f"Execution error: {e}"}