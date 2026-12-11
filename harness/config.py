"""Harness configuration. Reads .env; never prints secret values."""
from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(*_a, **_k):
        return False

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Platform the prompt will be deployed on. Chosen at Checkpoint 1.
PLATFORM = os.getenv("PLATFORM", "bolna")  # bolna | retell | harness

# LLM provider for the harness agent, customer and judge.
# gemini | openai | anthropic | subagent (subagent = Claude subagents driven from Claude Code, no key)
PROVIDER = os.getenv("HARNESS_PROVIDER", "gemini")

# Model parity (master prompt 10.4): the agent model must equal the model picked on the platform.
PLATFORM_MODEL = os.getenv("PLATFORM_MODEL", "gemini-2.5-flash")
AGENT_MODEL = os.getenv("AGENT_MODEL", PLATFORM_MODEL)
CUSTOMER_MODEL = os.getenv("CUSTOMER_MODEL", AGENT_MODEL)
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "gemini-2.5-pro")

# Bolna's documented default temperature is 0.1 (API reference, accessed 2026-12-11).
AGENT_TEMPERATURE = float(os.getenv("AGENT_TEMPERATURE", "0.1"))
CUSTOMER_TEMPERATURE = float(os.getenv("CUSTOMER_TEMPERATURE", "0.7"))
JUDGE_TEMPERATURE = float(os.getenv("JUDGE_TEMPERATURE", "0.0"))

# Bolna recommends max_tokens about 150 for voice. We allow a little more so a recap is not cut.
AGENT_MAX_TOKENS = int(os.getenv("AGENT_MAX_TOKENS", "220"))

N_RUNS = int(os.getenv("N_RUNS", "3"))
MAX_TURNS = int(os.getenv("MAX_TURNS", "26"))  # agent turns per simulated call, safety cap
RANDOM_SEED = int(os.getenv("RANDOM_SEED", "20261211"))

PROMPT_PATH = ROOT / "prompt" / "system_prompt.md"
SCENARIOS_PATH = ROOT / "scenarios" / "scenarios.yaml"
REPORTS_DIR = ROOT / "reports"

# Harness-only end-call marker. The adapter appends an instruction to emit this token after the
# closing line when PLATFORM == "harness". It never appears in prompt/system_prompt.md.
END_CALL_MARKER = "[END_CALL]"

# Persona test values (Checkpoint 1 defaults).
DEFAULT_VARIABLES = {
    "company_name": "Aangan Capital",
    "customer_name": "Rajesh Kumar",
    "agent_name": "Priya",
    "agent_gender": "Female",
    "current_date": "2026-12-15",
    "current_day": "Monday",
    "current_time": "11:20",
    "additional_context_from_rag": "",
    "language_to_speak": "English",
    "conversation_history": "",
    "customer_utterance": "",
}
AGENT_NAMES = {"female": "Priya", "male": "Rahul"}

# Rough list prices per 1M tokens (USD) used only for the cost checkpoint estimate.
PRICE_PER_M = {
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
    "gpt-5.4-mini": (0.40, 1.60),
    "gpt-4.1": (2.00, 8.00),
    "claude-sonnet-5": (3.00, 15.00),
}


def model_parity_note() -> str:
    if PROVIDER == "subagent":
        return ("MODEL PARITY: simulated with Claude subagents, not the deployment model "
                f"({PLATFORM_MODEL}). Results are indicative only.")
    if AGENT_MODEL != PLATFORM_MODEL:
        return (f"MODEL PARITY MISMATCH: harness agent model {AGENT_MODEL} differs from platform model "
                f"{PLATFORM_MODEL}.")
    return f"Model parity: harness agent model {AGENT_MODEL} equals the platform model, temperature {AGENT_TEMPERATURE}."


def have_key() -> bool:
    key = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}.get(PROVIDER)
    return bool(key and os.getenv(key))
