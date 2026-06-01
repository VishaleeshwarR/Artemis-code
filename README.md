# 🌌 Artemis Code CLI

Artemis Code CLI is a production-grade autonomous developer agent designed to scaffold, implement, and run full-stack applications directly from your command line. Leveraging local LLMs (via Ollama) with seamless cloud fallback (via OpenRouter), Artemis integrates multi-turn session tracking, local semantic RAG memory, and automated error-recovery guardrails to build complete, premium-quality software.

---

## 🚀 Key Features

* **Dual-Engine Model Architecture**: Prioritizes local generation using Ollama (`qwen2.5-coder:7b`) and falls back to a list of premium OpenRouter API models if the local service is offline.
* **Senior Architect Cloud Planner**: Employs advanced planning agents to scaffold multi-phase blueprints detailing exact folder hierarchies, dependency requirements, and detailed styling parameters before execution begins.
* **Retrieval-Augmented Generation (RAG)**: Integrates a local semantic memory bank using Ollama's `nomic-embed-text` embeddings and cosine similarity. It remembers past solutions and injects them as relevant context for new tasks.
* **Interactive Command Loop**: A CLI wrapper powered by `rich` to display dynamic ASCII banners, clean execution status updates, and live streaming outputs.
* **Intelligent Error Recovery**: An automated tracker classifies failures (`PATH_NOT_FOUND`, `COMMAND_NOT_FOUND`, `TIMEOUT`, `MODULE_NOT_FOUND`, etc.), increments retry thresholds, provides smart hints, and redirects agent strategies to prevent stuck loops.
* **Stuck-Loop Detection**: Monitors tool execution signatures and interrupts repetitive cycles (e.g., executing the same failing command three times) to enforce alternative approaches.
* **Robust Sandbox & Tooling**: Equipped with precise workspace managers, custom file editors (find-and-replace, append, insert-by-line), packages installer, and process tools for starting and monitoring long-running dev servers.

---

## 📁 Repository Structure

```
open-coding-agent/
├── agent/
│   ├── memory/
│   │   ├── conversation.py    # Manages assistant/user message context & prompt pinning
│   │   ├── embeddings.py      # Ollama embedding query and cosine similarity formulas
│   │   ├── error_tracker.py   # Classifies errors and manages retry/approach boundaries
│   │   ├── project_manager.py # Automatically structures and names workspace projects
│   │   ├── session_manager.py # Handles auto-saving and resuming session state JSONs
│   │   └── vector_store.py    # JSON-based local DB for semantic RAG memory entries
│   ├── models/
│   │   ├── local_model.py     # Local Ollama client with OpenRouter API fallback pipeline
│   │   └── planner_model.py   # Multi-phase system planning generator via cloud models
│   ├── prompts/
│   │   ├── prompt_builder.py  # Message formatting templates (errors, files list, tools)
│   │   └── system_prompt.py   # Structured system prompts, quality rules, and tool docs
│   ├── runtime/
│   │   ├── process_manager.py # Process management (stdin, stdout, stderr, process lifespans)
│   │   └── workspace.py       # Sandbox workspace tree builder and path resolver
│   ├── tools/
│   │   ├── editor.py          # File editing actions (edit_file, insert_at_line, append_file)
│   │   ├── files.py           # Core file utilities (read_file, write_file, list_files)
│   │   ├── packages.py        # Python dependency installers
│   │   ├── process_tools.py   # Background process controllers
│   │   ├── search.py          # Grep-like recursive file searches
│   │   ├── terminal.py        # Synchronous shell command executors
│   │   └── tool_registry.py   # Maps schemas and definitions for LLM parsing
│   └── utils.py               # Robust JSON extraction and brace-depth trackers
├── cli.py                     # Main interactive CLI client & agent loop
├── requirements.txt           # External Python dependencies
└── main.py                    # Application entry-point stub
```

---

## 🛠️ Prerequisites & Setup

### 1. Install Python Dependencies
Artemis runs on **Python 3.8+**. Install the required libraries via `pip`:
```bash
pip install -r requirements.txt
```

### 2. Configure Local Ollama (Recommended)
Artemis leverages local LLMs for agent reasoning and embeddings. 
1. Download and install [Ollama](https://ollama.com/).
2. Pull the required models:
   ```bash
   ollama pull qwen2.5-coder:7b
   ollama pull nomic-embed-text
   ```
3. Make sure the Ollama server is running:
   ```bash
   ollama serve
   ```

### 3. Add Environment Variables
Create a `.env` file in the root directory:
```env
# Required for planning models and Ollama offline fallback:
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

---

## 🎮 How to Run

Launch the interactive CLI by running:
```bash
python cli.py
```

### Command Line Flags
- **Resume Session**: Resume your last active conversation session automatically.
  ```bash
  python cli.py --resume
  ```
- **Offline Mode**: Run entirely offline without making any API requests to OpenRouter (skips cloud planning and fallbacks).
  ```bash
  python cli.py --offline
  ```

---

## ⚙️ Architecture & Mechanics

### 1. The Planning Phase
Before writing code, Artemis submits the task description to the **Cloud Planner** (`planner_model.py`). The planner generates a structured Markdown blueprint divided into logical phases, detailing:
- Required package installations
- Target directory hierarchies and component specifications
- Strict UI/UX design themes (e.g., modern glassmorphic headers, curated HSL color schemes, and micro-animations via `framer-motion`)

### 2. The Execution Loop
The CLI starts a multi-step execution loop:
1. **RAG Context Retrieval**: The local vector store (`vector_store.py`) scans past successful solutions matching the prompt and injects them.
2. **LLM Reasoning**: The local model (`local_model.py`) is queried with the conversation state. It must output a single JSON block calling a registered tool.
3. **Sandbox Execution**: The tool is dispatched, run safely inside the workspace, and results are returned to the conversation state.
4. **Repetition Guard**: If the agent performs the exact same action repeatedly without success, the loop triggers a strategy change, prompting the model to try a different direction.
5. **Autosave**: The session state is persisted after every single step.

### 3. Smart Error Recovery
When a tool returns an error, the `ErrorTracker` classifies the issue:
* **`PATH_NOT_FOUND`**: Prompts the agent to inspect the folder structure and avoid directory commands.
* **`COMMAND_NOT_FOUND`**: Directs the agent to check spellings, install packages, or prefix command execution with `npx`.
* **`TIMEOUT`**: Identifies long-running dev servers and instructs the agent to run them as a background process instead of a synchronous command.
* **`UNKNOWN` / Max Retries**: If the agent reaches 5 consecutive failures, execution pauses, and the agent prompts the user directly in the console for manual guidance.

---

## 🎨 UI/UX Styling Guidelines (For Web Scaffolding)
Artemis builds frontend systems conforming to high-end UI/UX standards:
* **Glassmorphism**: Translucent panels (`backdrop-blur-md bg-white/[0.03]`), thin borders, and radial glowing mesh gradients.
* **Typography**: Premium font injection (e.g., Space Grotesk, Syne, Outfitters) via `@import` rules in global styles.
* **Micro-interactions**: Scaling buttons on tap, y-axis translations on card hover, and custom SVG diagrams.
* **Zero Placeholders**: Fully written copy and content with domain-specific vocabulary.

---

## 📜 License
This project is open-source and available under the MIT License.
