"""Artemis Code CLI — Production-grade autonomous coding agent client.

Integrates workspace directory management, multi-turn chat sessions,
RAG local vector search, OpenRouter planner backoffs, and loop-preventing error trackers.
"""
import os
import sys
import uuid
from dotenv import load_dotenv

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# Import local models and core utilities
from agent.models.local_model import generate as local_generate
from agent.models.planner_model import plan as cloud_plan
from agent.planner.tool_executor import execute_tool
from agent.memory.project_manager import create_project

from agent.memory.conversation import Conversation
from agent.memory.error_tracker import ErrorTracker
from agent.memory.session_manager import SessionManager
from agent.memory.vector_store import VectorStore
from agent.runtime.workspace import Workspace

from agent.prompts.system_prompt import get_system_prompt
from agent.prompts.prompt_builder import (
    build_tool_result_message,
    build_error_recovery_message,
    build_files_update_message
)
from agent.utils import parse_tool_response

# Tool workspace setup imports
from agent.tools.files import set_workspace as set_files_ws
from agent.tools.terminal import set_workspace as set_terminal_ws, set_console as set_terminal_console
from agent.tools.process_tools import set_workspace as set_process_ws
from agent.tools.search import set_workspace as set_search_ws
from agent.tools.editor import set_workspace as set_editor_ws

load_dotenv()
console = Console()

ARTEMIS_ASCII = r"""
    ___         __                  _         ______           __
   /   |  _____/ /____  ____ ___  (_)____   / ____/___  ____/ /__
  / /| | / ___/ __/ _ \/ __ `__ \/ / ___/  / /   / __ \/ __  / _ \
 / ___ |/ /  / /_/  __/ / / / / / (__  )  / /___/ /_/ / /_/ /  __/
/_/  |_/_/   \__/\___/_/ /_/ /_/_/____/   \____/\____/\__,_/\___/
"""


def init_workspace_in_tools(workspace):
    """Register the active workspace across all tool files."""
    set_files_ws(workspace)
    set_terminal_ws(workspace)
    set_terminal_console(console)  # inject Rich console for live streaming
    set_process_ws(workspace)
    set_search_ws(workspace)
    set_editor_ws(workspace)


def print_banner():
    """Print the purple themed Artemis Code logo."""
    logo = Text(ARTEMIS_ASCII, style="bold purple")
    banner = Panel(
        logo,
        title="[bold white]v1.0.0[/bold white]",
        border_style="purple",
        subtitle="[bold magenta]Autonomous Developer Agent[/bold magenta]"
    )
    console.print(banner)


def main():
    # Force UTF-8 encoding on standard streams to prevent Windows console encoding crashes
    import sys
    if sys.stdout.encoding != 'utf-8':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except AttributeError:
            pass
    if sys.stderr.encoding != 'utf-8':
        try:
            sys.stderr.reconfigure(encoding='utf-8')
        except AttributeError:
            pass

    print_banner()

    session_manager = SessionManager()
    vector_store = VectorStore()
    error_tracker = ErrorTracker()

    # Parse args for session resume or settings
    resume_session = "--resume" in sys.argv
    offline_mode = "--offline" in sys.argv

    session_id = None
    session_data = None

    if resume_session:
        latest = session_manager.get_latest_session()
        if latest:
            session_id = latest["session_id"]
            session_data = latest["data"]
            console.print(f"[bold green]Resuming latest session: {session_id}[/bold green]")
        else:
            console.print("[yellow]No session found to resume. Starting new session.[/yellow]")

    if not session_id:
        session_id = str(uuid.uuid4())[:8]

    # Main Command Loop
    while True:
        try:
            user_input = input("\nYou > ")
            if user_input.strip().lower() in ["exit", "quit"]:
                console.print("[purple]Goodbye![/purple]")
                break
            if not user_input.strip():
                continue

            # Create or resolve project path
            project_name, project_path = create_project(user_input)
            workspace = Workspace(project_path)
            init_workspace_in_tools(workspace)

            console.print(f"\n[bold purple]PROJECT:[/bold purple] {project_name}")
            console.print(f"[bold purple]PATH:[/bold purple] {project_path}")

            # RAG Memory Search: Inject past solutions if similar
            past_memories = vector_store.search(user_input, top_k=2)
            memory_context = ""
            if past_memories:
                memory_context = "\n\nPAST SOLUTIONS/CONTEXT FROM MEMORY:\n"
                for m in past_memories:
                    memory_context += f"- {m['text']}\n"
                console.print(f"[bold magenta]RAG:[/bold magenta] Retrieved {len(past_memories)} memory entries.")

            # Detect available tools in the environment
            import shutil
            env_facts = []
            if shutil.which("docker"):
                env_facts.append("Docker is available.")
            else:
                env_facts.append("Docker is NOT installed. Do NOT use docker or docker-compose. Use 'node' directly.")
            if shutil.which("mongod"):
                env_facts.append("MongoDB is available locally.")
            else:
                env_facts.append("MongoDB is NOT installed. Use a JSON file or sqlite3 for local storage instead.")
            if shutil.which("npm"):
                env_facts.append("npm is available.")
            env_facts_str = "\n".join(f"- {f}" for f in env_facts)

            # Cloud Planning (OpenRouter with backoff & fallback)
            console.print("\n[bold purple]Planning Project...[/bold purple]")
            planning_prompt = (
                f"Build a production-quality implementation plan for the following task.\n\n"
                f"ENVIRONMENT (you MUST respect these constraints):\n{env_facts_str}\n\n"
                "REQUIREMENTS:\n"
                "- Plan as many phases as needed (not limited to 5 steps)\n"
                "- For websites: plan hero sections, animated components, responsive layouts, modern UI\n"
                "- Prefer Vite + React for web projects (faster than create-react-app)\n"
                "- Prefer framer-motion for animations, react-router-dom for routing\n"
                "- Use MUI or Tailwind CSS for styling\n"
                "- List exact file names and components to create in each phase\n"
                "- Include specific UI/UX details: color scheme, animations, interactions\n"
                "- All commands must work on Windows with cmd.exe\n\n"
                f"TASK:\n{user_input}"
            )
            if memory_context:
                planning_prompt += f"\n\nRELEVANT PAST SOLUTIONS:\n{memory_context}"

            project_plan = cloud_plan(planning_prompt, use_cache=not offline_mode)

            # Display plan in panel
            console.print(
                Panel(
                    project_plan,
                    title="[bold purple]Artemis Implementation Plan[/bold purple]",
                    border_style="purple"
                )
            )

            # Initialize Conversation
            workspace_files = workspace.get_project_tree()
            sys_prompt = get_system_prompt(
                project_name, project_path, project_plan, workspace_files,
                env_facts=env_facts_str
            )
            convo = Conversation(sys_prompt)

            # Pin initial instruction and planning
            convo.add_user(f"TASK: {user_input}")
            convo.pin_initial_messages(1)

            error_tracker.reset()

            # Execute Steps — allow more steps for complex projects
            max_steps = 120
            task_completed = False
            last_files_list = None

            # Same-tool repetition tracker to prevent diagnosis loops
            last_tool_sig = None  # (tool_name, key_arg)
            same_tool_streak = 0
            MAX_SAME_TOOL_STREAK = 3

            for step in range(max_steps):
                console.print(f"\n[purple]*[/purple] [bold white]Step {step + 1}/{max_steps}[/bold white]")

                # Refresh current files context
                files = workspace.get_project_tree()
                if files != last_files_list:
                    convo.add_user(build_files_update_message(files))
                    last_files_list = files

                # Query Assistant
                try:
                    response = local_generate(convo.to_messages())
                except Exception as e:
                    console.print(f"\n[bold red]Local LLM Request Failed:[/bold red] {e}")
                    break

                # Extract tool call
                tool_data = parse_tool_response(response)
                if not tool_data:
                    # Model provided text instead of JSON
                    console.print(f"\n[bold yellow]Reasoning Output:[/bold yellow]\n{response.strip()}")
                    convo.add_assistant(response)
                    convo.add_user("You must output ONLY valid JSON format calling a tool.")
                    continue

                tool_name = tool_data["tool"]
                args = tool_data.get("args", {})

                # Print clean description of action
                console.print(f"  [bold magenta]Action:[/bold magenta] {tool_name}")
                if "command" in args:
                    console.print(f"  [bold grey70]Command:[/bold grey70] {args['command']}")
                    if tool_name in ("run_command", "start_process"):
                        console.rule("[dim purple]Terminal Output[/dim purple]", style="dim purple")
                elif "path" in args:
                    console.print(f"  [bold grey70]Path:[/bold grey70] {args['path']}")

                # --- Same-tool repetition guard ---
                # Build a signature from tool name + primary arg value
                primary_arg = args.get("command") or args.get("query") or args.get("path") or ""
                tool_sig = (tool_name, str(primary_arg)[:80])
                if tool_sig == last_tool_sig:
                    same_tool_streak += 1
                else:
                    same_tool_streak = 1
                    last_tool_sig = tool_sig

                if same_tool_streak > MAX_SAME_TOOL_STREAK:
                    console.print(
                        f"  [bold red]LOOP DETECTED:[/bold red] Same tool '{tool_name}' called "
                        f"{same_tool_streak} times in a row. Forcing strategy change."
                    )
                    convo.add_assistant(response)
                    convo.add_user(
                        f"STOP. You have called '{tool_name}' {same_tool_streak} times in a row with no progress. "
                        "This is a STUCK LOOP. You MUST change your approach entirely. "
                        "Do something different: write a file, run a different command, or call complete_task if the project is already done."
                    )
                    same_tool_streak = 0
                    last_tool_sig = None
                    continue

                # Catch Task Completion
                if tool_name == "complete_task":
                    summary = args.get("summary", "Task Completed")
                    console.print(Panel(summary, title="[bold green]Task Success[/bold green]", border_style="green"))
                    task_completed = True
                    convo.add_assistant(response)

                    # Save result to Vector Store RAG
                    vector_store.add_solution(user_input, summary)
                    break

                # Execute Tool
                result = execute_tool(response)

                # Record outcome in tracker to prevent looping
                is_failed = False
                error_msg = ""
                if isinstance(result, dict):
                    if "error" in result:
                        is_failed = True
                        error_msg = result["error"]
                    elif result.get("returncode") not in [0, None]:
                        is_failed = True
                        error_msg = result.get("stderr", "Command returned non-zero exit code.")
                    elif result.get("status") == "failed":
                        # process_manager returns status=failed when process exits with error
                        is_failed = True
                        error_msg = result.get("stderr", "Background process failed.")
                    # NOTE: status=running is NOT a failure — it means the server is up

                # Format response for the next turn
                if is_failed:
                    err_info = error_tracker.record_error(args.get("command", tool_name), error_msg)
                    console.print(f"  [bold red]Status: Failed[/bold red] (Attempt {err_info['retries']})")

                    if err_info["action"] == "ask_user":
                        console.print(f"\n[bold yellow]{err_info['hint']}[/bold yellow]")
                        user_guidance = input("Provide guidance / fix: ")
                        convo.add_user(f"User suggested: {user_guidance}")
                        error_tracker.record_success()
                    else:
                        recovery_msg = build_error_recovery_message(
                            error_tracker.classify_error(error_msg),
                            args.get("command", tool_name),
                            error_msg,
                            err_info["retries"]
                        )
                        convo.add_assistant(response)
                        convo.add_user(recovery_msg)
                else:
                    # Reset consecutive failures only for active/modifying tools, not diagnostic ones
                    diagnostic_tools = {"read_file", "list_files", "search_files", "find_files", "read_process"}
                    if tool_name not in diagnostic_tools:
                        error_tracker.record_success()

                    convo.add_assistant(response)
                    result_msg = build_tool_result_message(tool_name, args, result)
                    convo.add_user(result_msg)

                # Auto-save session state
                session_manager.save_session(session_id, {
                    "project_name": project_name,
                    "project_path": project_path,
                    "plan": project_plan,
                    "messages": convo.messages
                })

            if not task_completed:
                console.print("\n[bold red]Reached maximum steps or execution halted.[/bold red]")

        except KeyboardInterrupt:
            console.print("\n[bold yellow]Session interrupted. Saving state...[/bold yellow]")
            break
        except EOFError:
            console.print("\n[purple]Input stream reached EOF. Exiting. Goodbye![/purple]")
            break
        except Exception as e:
            console.print(f"\n[bold red]Exception occurred in loop:[/bold red] {e}")


if __name__ == "__main__":
    main()