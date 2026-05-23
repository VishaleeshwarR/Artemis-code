"""Search tools for finding content in project files."""
import os
import fnmatch

_workspace = None


def set_workspace(ws):
    global _workspace
    _workspace = ws


def search_files(query, path=".", max_results=20):
    """Search for text pattern in files recursively.
    Returns matches with file, line number, and content.
    """
    results = []
    search_path = _workspace.resolve(path) if _workspace else path
    skip_dirs = {'node_modules', '.git', '__pycache__', 'venv', '.venv', 'dist', 'build'}

    for root, dirs, files in os.walk(search_path):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                    for i, line in enumerate(f, 1):
                        if query.lower() in line.lower():
                            rel = os.path.relpath(fpath, search_path)
                            results.append({
                                "file": rel.replace("\\", "/"),
                                "line": i,
                                "content": line.strip()[:200]
                            })
                            if len(results) >= max_results:
                                return {"matches": results, "truncated": True}
            except (PermissionError, OSError):
                continue
    return {"matches": results, "truncated": False}


def find_files(pattern, path="."):
    """Find files matching a glob pattern (e.g. '*.py', '*.jsx')."""
    results = []
    search_path = _workspace.resolve(path) if _workspace else path
    skip_dirs = {'node_modules', '.git', '__pycache__', 'venv', '.venv', 'dist', 'build'}

    for root, dirs, files in os.walk(search_path):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in files:
            if fnmatch.fnmatch(fname, pattern):
                rel = os.path.relpath(os.path.join(root, fname), search_path)
                results.append(rel.replace("\\", "/"))
    return {"files": results}
