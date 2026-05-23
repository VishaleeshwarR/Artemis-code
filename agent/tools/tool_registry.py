"""Registry mapping tool names to actual functions and listing descriptions."""
from agent.tools.files import read_file, write_file, list_files
from agent.tools.terminal import run_command
from agent.tools.packages import install_package
from agent.tools.process_tools import (
    start_background_process,
    read_background_process,
    stop_background_process
)
from agent.tools.search import search_files, find_files
from agent.tools.editor import edit_file, insert_at_line, append_file

TOOLS = {
    "read_file": read_file,
    "write_file": write_file,
    "list_files": list_files,
    "run_command": run_command,
    "install_package": install_package,
    "start_process": start_background_process,
    "read_process": read_background_process,
    "stop_process": stop_background_process,
    "search_files": search_files,
    "find_files": find_files,
    "edit_file": edit_file,
    "insert_at_line": insert_at_line,
    "append_file": append_file,
}

TOOL_DESCRIPTIONS = {
    "read_file": {
        "args": {"path": "str"},
        "desc": "Read contents of a file relative to workspace."
    },
    "write_file": {
        "args": {"path": "str", "content": "str"},
        "desc": "Create or completely overwrite a file relative to workspace."
    },
    "list_files": {
        "args": {"path": "str (optional, default '.')"},
        "desc": "List files and directories at the specified path."
    },
    "run_command": {
        "args": {"command": "str"},
        "desc": "Run a shell command. Use ONLY for fast commands. Do NOT run dev servers or long commands here."
    },
    "install_package": {
        "args": {"package": "str"},
        "desc": "Install a pip package (python environment)."
    },
    "start_process": {
        "args": {"command": "str"},
        "desc": "Start a long-running background server (e.g. npm run dev, python server)."
    },
    "read_process": {
        "args": {"pid": "int"},
        "desc": "Check stdout/stderr logs of a running background process."
    },
    "stop_process": {
        "args": {"pid": "int"},
        "desc": "Kill a background process."
    },
    "search_files": {
        "args": {"query": "str", "path": "str (optional)"},
        "desc": "Search recursively for a text pattern in files (grep)."
    },
    "find_files": {
        "args": {"pattern": "str", "path": "str (optional)"},
        "desc": "Find files matching glob pattern (e.g. '*.js')."
    },
    "edit_file": {
        "args": {"path": "str", "old_content": "str", "new_content": "str"},
        "desc": "Find 'old_content' in file and replace it with 'new_content'."
    },
    "insert_at_line": {
        "args": {"path": "str", "line_number": "int", "content": "str"},
        "desc": "Insert a line of text at the given 1-based line number."
    },
    "append_file": {
        "args": {"path": "str", "content": "str"},
        "desc": "Append text to the end of a file."
    },
    "complete_task": {
        "args": {"summary": "str"},
        "desc": "Complete the user's task and exit the agent loop."
    }
}