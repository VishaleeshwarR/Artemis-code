import os
import re


WORKSPACE_ROOT = "workspace"


def sanitize_project_name(name):

    name = name.lower()

    name = name.replace(" ", "_")

    name = re.sub(
        r"[^a-zA-Z0-9_]",
        "",
        name
    )

    return name


def create_project(user_input):

    words = user_input.split()

    project_name = "_".join(words[:3])

    project_name = sanitize_project_name(
        project_name
    )

    project_path = os.path.join(
        WORKSPACE_ROOT,
        project_name
    )

    os.makedirs(
        project_path,
        exist_ok=True
    )

    return project_name, project_path