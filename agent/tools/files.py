"""File operations using Workspace for path resolution."""
import os

_workspace = None


def set_workspace(ws):
    """Set the workspace instance for path resolution."""
    global _workspace
    _workspace = ws


def get_cwd():
    """Get current working directory."""
    if _workspace:
        return _workspace.get_cwd()
    return os.getcwd()


def resolve_path(path):
    """Resolve a path relative to workspace."""
    if _workspace:
        return _workspace.resolve(path)
    return os.path.normpath(path)


def write_file(path, content):
    """Write content to a file, creating directories as needed."""
    full_path = resolve_path(path)
    directory = os.path.dirname(full_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return f"File written: {path}"


def read_file(path):
    """Read content from a file."""
    full_path = resolve_path(path)
    if not os.path.exists(full_path):
        return (
            f"ERROR: File not found -> {path} (resolved: {full_path}). "
            "Use list_files to see available files."
        )
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
        if len(content) > 5000:
            return (
                content[:5000]
                + f"\n\n[FILE TRUNCATED - showing first 5000 of {len(content)} chars]"
            )
        return content
    except UnicodeDecodeError:
        return f"ERROR: Cannot read binary file -> {path}"


def list_files(path="."):
    """List files and directories at the given path."""
    full_path = resolve_path(path)
    if not os.path.exists(full_path):
        return f"ERROR: Directory not found -> {path} (resolved: {full_path})"
    try:
        entries = []
        for item in sorted(os.listdir(full_path)):
            item_path = os.path.join(full_path, item)
            prefix = "[DIR]" if os.path.isdir(item_path) else "[FILE]"
            entries.append(f"{prefix} {item}")
        return entries if entries else ["(empty directory)"]
    except PermissionError:
        return f"ERROR: Permission denied -> {path}"