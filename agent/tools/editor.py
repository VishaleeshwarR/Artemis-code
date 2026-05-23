"""File editing tools that don't require rewriting entire files."""
import os

_workspace = None


def set_workspace(ws):
    global _workspace
    _workspace = ws


def edit_file(path, old_content, new_content):
    """Find and replace content in a file (like a patch)."""
    full_path = _workspace.resolve(path) if _workspace else path
    if not os.path.exists(full_path):
        return {"error": f"File not found: {path}"}
    with open(full_path, 'r', encoding='utf-8') as f:
        content = f.read()
    if old_content not in content:
        return {"error": "Target content not found in file. Use read_file to check current content."}
    content = content.replace(old_content, new_content, 1)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return {"status": "success", "file": path}


def insert_at_line(path, line_number, content):
    """Insert content at a specific line number."""
    full_path = _workspace.resolve(path) if _workspace else path
    if not os.path.exists(full_path):
        return {"error": f"File not found: {path}"}
    with open(full_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    line_number = max(1, min(int(line_number), len(lines) + 1))
    lines.insert(line_number - 1, content + '\n')
    with open(full_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)
    return {"status": "success", "file": path, "line": line_number}


def append_file(path, content):
    """Append content to end of file."""
    full_path = _workspace.resolve(path) if _workspace else path
    if not os.path.exists(full_path):
        return {"error": f"File not found: {path}"}
    with open(full_path, 'a', encoding='utf-8') as f:
        f.write(content)
    return {"status": "success", "file": path}
