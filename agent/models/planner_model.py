"""Cloud planner model — generates smart, phased implementation plans."""
import os
import time
import hashlib
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("OPENROUTER_API_KEY")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
) if api_key else None

MODELS = [
    "google/gemma-3-27b-it:free",
    "meta-llama/llama-3.1-8b-instruct:free",
    "openai/gpt-4o-mini",
    "meta-llama/llama-3.3-70b-instruct",
]

CACHE_DIR = BASE_DIR / "cache" / "plans"

PLANNER_SYSTEM_PROMPT = """You are a senior software architect and elite UI/UX engineer.
Your job is to write incredibly detailed, professional, and structured implementation plans for an autonomous coding agent to execute.

DESIGN & UI/UX REQUIREMENTS:
- Premium Aesthetics: Websites must look like modern, premium SaaS or top-tier tech products. Avoid basic/plain designs.
- Color Palette: Unless specified otherwise, use a sleek, cohesive dark purple tech theme:
  - Backgrounds: Dark charcoal or deep indigo/violet/purple (e.g., `#090312`, `#0f051d`, or Tailwind `slate-950`/`neutral-950` with purple tints).
  - Accents: Vibrant neon purples, magentas, and fuchsias (e.g., `#a855f7`, `#d946ef`, `#3b82f6` for secondary).
  - Text: High contrast but soft (e.g., white titles, Tailwind `slate-300` body, purple-accented muted labels).
- Micro-interactions & Animations:
  - Sticky Navbar with glassmorphism (`backdrop-filter: blur(12px)`), thin border at the bottom, active link highlights, and clean mobile hamburger menu.
  - Interactive Hover Effects: Buttons that expand/glow on hover; cards that translate upwards, grow shadows, or show glowing borders.
  - Smooth Page Loads: Use CSS transitions or `framer-motion` for slide-ins, fade-ins, and active scroll reveals.
  - Interactive stats displays, specs sheets, custom progress bars, or charts.
- Content Quality: Use complete, engaging copy. Never use placeholder text like "Lorem Ipsum". Every section must be rich with domain-specific terms (e.g. for a legged robotics team: mention quadrupeds, torque-dense actuators, Inverse Kinematics, ROS2 integration, degrees of freedom, etc.).

PLANNING & STRUCTURE RULES:
- Wise, Multi-phase Blueprint: Do NOT restrict yourself to a standard 5-step process. Use as many phases as necessary (e.g. 6 to 9 phases) to achieve absolute completeness.
- Exact File Blueprints: List the EXACT file paths, filenames, and component structure for the coding agent.
- Component Organization: Plan files logically in clean directories (e.g., `src/components/Navbar.jsx`, `src/components/HeroSection.jsx`, `src/components/RobotCard.jsx`, `src/pages/Home.jsx`, `src/pages/Robots.jsx`, `src/pages/Competitions.jsx`).
- Dependencies: Specify installing all required packages (e.g. `framer-motion`, `lucide-react` for beautiful icons, `react-router-dom` for multi-page, etc.) before writing the code.
- Tailwind Configuration: Include setting up `tailwind.config.js` or a premium `index.css` design system with custom CSS variables, gradients, and utility classes.
- Command syntax: Ensure every terminal command for subfolders is properly prefixed with `cd <subfolder> && <command>` to maintain correct directory state.
- Environment Constraints: Never use MongoDB or Docker unless explicitly listed as available in the prompt facts.

OUTPUT FORMAT:
Generate a structured, Markdown implementation plan with clear phase headers. For each phase, describe:
1. Goals & Milestones
2. Exact files to create or modify (with paths)
3. Step-by-step implementation instructions with design hints (styling class suggestions, CSS variables, motion transitions)."""


def _hash_prompt(prompt):
    return hashlib.md5(prompt.encode("utf-8")).hexdigest()[:12]


def plan(prompt, use_cache=True):
    """Generate a detailed implementation plan with backoff and caching."""
    if use_cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file = CACHE_DIR / f"{_hash_prompt(prompt)}.txt"
        if cache_file.exists():
            return cache_file.read_text(encoding="utf-8")

    if not client:
        return _offline_plan(prompt)

    last_error = None
    for model in MODELS:
        for attempt in range(2):
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt}
                    ],
                    timeout=30
                )
                result = response.choices[0].message.content

                if use_cache:
                    cache_file.write_text(result, encoding="utf-8")

                return result

            except Exception as e:
                last_error = e
                err_str = str(e)

                if "429" in err_str or "rate limit" in err_str.lower():
                    wait = min(2 ** (attempt + 1), 30)
                    print(f"  Rate limited on {model}. Retrying in {wait}s...")
                    time.sleep(wait)
                    continue
                elif "401" in err_str or "auth" in err_str.lower():
                    break
                else:
                    if attempt < 3:
                        time.sleep(2)
                        continue
                    break

        print(f"  Failed with {model}. Trying next...")

    print(f"  All planner models failed. Last error: {last_error}")
    return _offline_plan(prompt)


def _offline_plan(prompt):
    """Structured offline fallback plan."""
    return (
        "## Offline Implementation Plan\n\n"
        "### Phase 1 — Project Setup\n"
        "- Scaffold with Vite + React: `npm create vite@latest project-name -- --template react`\n"
        "- Install dependencies: Tailwind CSS or MUI, react-router-dom, framer-motion\n"
        "- Set up folder structure: src/components/, src/pages/, src/hooks/, src/assets/\n\n"
        "### Phase 2 — Design System\n"
        "- Define color palette, typography, spacing in a theme file\n"
        "- Create global CSS with CSS variables\n"
        "- Build reusable base components: Button, Card, Section wrapper\n\n"
        "### Phase 3 — Core Components\n"
        "- Build Navbar with responsive mobile menu\n"
        "- Build Footer\n"
        "- Build HeroSection with animated headline\n\n"
        "### Phase 4 — Pages\n"
        "- Implement each page with full content and layout\n"
        "- Add scroll animations and interactive elements\n\n"
        "### Phase 5 — Polish & Launch\n"
        "- Add hover effects, transitions, loading states\n"
        "- Verify all routes work\n"
        "- Start dev server and confirm site loads\n\n"
        f"Task: {prompt}"
    )