"""
Workspace manager for path resolution and working directory tracking.
Fixes the critical bug where 'cd' commands in subprocesses don't persist.
"""
import os
import re


class Workspace:
    """Manages working directory and path resolution for the coding agent."""

    def __init__(self, root_path):
        self.root = os.path.abspath(root_path)
        self.cwd = self.root
        os.makedirs(self.root, exist_ok=True)

    def resolve(self, path):
        """Resolve a relative path against current working directory.

        Handles both / and \\ separators. Absolute paths returned as-is.
        """
        if not path:
            return self.cwd
        path = path.replace("\\", "/")
        if os.path.isabs(path):
            return os.path.normpath(path)
        
        # Avoid duplicate nesting (e.g., CWD is .../ArtemisRobotics and path is ArtemisRobotics/index.css)
        cwd_dir_name = os.path.basename(self.cwd)
        parts = path.split('/')
        if parts and parts[0] == cwd_dir_name:
            return os.path.normpath(os.path.join(self.root, path))
            
        return os.path.normpath(os.path.join(self.cwd, path))

    def change_dir(self, path):
        """Change working directory. Validates target exists."""
        target = self.resolve(path)
        if not os.path.exists(target):
            return {"error": f"Directory not found: {path} (resolved: {target})"}
        if not os.path.isdir(target):
            return {"error": f"Not a directory: {path}"}
        self.cwd = target
        return {"status": "success", "cwd": self.cwd}

    def get_cwd(self):
        """Return current working directory."""
        return self.cwd

    def get_relative_cwd(self):
        """Return cwd relative to root."""
        try:
            return os.path.relpath(self.cwd, self.root)
        except ValueError:
            return self.cwd

    def parse_cd_command(self, command):
        """Parse 'cd X && rest' patterns from a command string.

        Returns:
            (cd_target, remaining_command) — cd_target is None if no cd found.
        """
        command = command.strip()

        # Match: cd <path> && <rest>
        match = re.match(
            r'^cd\s+([^\s&]+)\s*&&\s*(.+)$',
            command,
            re.IGNORECASE
        )
        if match:
            return match.group(1), match.group(2).strip()

        # Match: cd <path> (standalone)
        match = re.match(r'^cd\s+(.+)$', command, re.IGNORECASE)
        if match:
            return match.group(1).strip(), None

        return None, command

    def list_files(self, path="."):
        """List files at the resolved path."""
        full_path = self.resolve(path)
        if not os.path.exists(full_path):
            return []
        try:
            return os.listdir(full_path)
        except PermissionError:
            return []

    def file_exists(self, path):
        """Check if a file exists at the resolved path."""
        return os.path.exists(self.resolve(path))

    def ensure_dir(self, path):
        """Create directory if it doesn't exist."""
        os.makedirs(self.resolve(path), exist_ok=True)

    def get_project_tree(self, max_depth=3, max_files=100):
        """Get a compact tree view of the project for context."""
        entries = []
        count = 0
        skip_dirs = {'node_modules', '.git', '__pycache__', 'venv',
                     '.venv', '.next', 'dist', 'build'}

        for root, dirs, files in os.walk(self.root):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            depth = root.replace(self.root, "").count(os.sep)
            if depth >= max_depth:
                dirs.clear()
                continue
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), self.root)
                entries.append(rel.replace("\\", "/"))
                count += 1
                if count >= max_files:
                    entries.append(f"... and more files (truncated at {max_files})")
                    return entries
        return entries
