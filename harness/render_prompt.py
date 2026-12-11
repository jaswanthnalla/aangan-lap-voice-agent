"""Fill {{variables}} in the master prompt and adapt it to a platform or to the harness.

Modes
  chat             history is sent as chat messages; conversation_history and customer_utterance are
                   substituted with empty strings (this is how Bolna and Retell actually work).
  history_in_prompt  the two variables are filled with a text log and the latest utterance.

Platforms
  bolna    keeps {{var}} (Bolna accepts {var} and {{var}}); appends nothing.
  retell   keeps {{var}}.
  harness  appends the END_CALL marker instruction so the simulator can detect the end of the call.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

from . import config

PLACEHOLDER = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")

HARNESS_ADAPTER = (
    "\n\nHarness end-of-call signal. This simulator cannot hang up by itself. Whenever the call should end "
    "according to the rules above, finish your closing sentence and then write the exact token "
    f"{config.END_CALL_MARKER} on a new line. Write nothing after it. Never write the token otherwise."
)

BOLNA_HANGUP_PROMPT = (
    "End the call when the agent has said its closing line after any of these: the customer is not the right "
    "person or it is a wrong number; a callback time has been agreed or the customer gave none after one ask; "
    "the customer does not meet the criteria and has been told so; the customer has been told a loan transfer "
    "specialist will contact them; the customer has been told a senior loan expert will call back; the customer "
    "declined the maximum amount, is not interested, asked not to be called, was abusive after a warning, "
    "or stayed silent after a check-in; a voicemail or answering machine answered."
)


def load_master(path: Path | None = None) -> str:
    return (path or config.PROMPT_PATH).read_text(encoding="utf-8")


def to_platform_syntax(text: str, platform: str) -> str:
    # Bolna's canonical form is {var}; {{var}} is also accepted (docs, accessed 2026-12-11).
    # We keep {{var}} on both platforms so one text serves both.
    return text


def render(variables: Dict[str, str], mode: str = "chat", platform: str | None = None,
           history: List[Tuple[str, str]] | None = None, utterance: str = "",
           master: str | None = None) -> str:
    platform = platform or config.PLATFORM
    text = master if master is not None else load_master()
    values = dict(config.DEFAULT_VARIABLES)
    values.update({k: ("" if v is None else str(v)) for k, v in variables.items()})
    if mode == "chat":
        values["conversation_history"] = ""
        values["customer_utterance"] = ""
    else:
        values["conversation_history"] = "\n".join(f"{r}: {c}" for r, c in (history or []))
        values["customer_utterance"] = utterance

    def sub(m: re.Match) -> str:
        return values.get(m.group(1), m.group(0))

    text = PLACEHOLDER.sub(sub, text)
    text = to_platform_syntax(text, platform)
    if platform == "harness":
        text += HARNESS_ADAPTER
    return text


def unsubstituted(text: str) -> List[str]:
    return sorted(set(PLACEHOLDER.findall(text)))


def variables_used(master: str | None = None) -> List[str]:
    return sorted(set(PLACEHOLDER.findall(master if master is not None else load_master())))


if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", default=config.PLATFORM)
    ap.add_argument("--mode", default="chat")
    ap.add_argument("--gender", default="Female")
    ap.add_argument("--language", default="English")
    ap.add_argument("--vars", help="JSON of extra variables")
    a = ap.parse_args()
    v = {"agent_gender": a.gender, "language_to_speak": a.language,
         "agent_name": config.AGENT_NAMES.get(a.gender.lower(), config.DEFAULT_VARIABLES["agent_name"])}
    if a.vars:
        v.update(json.loads(a.vars))
    out = render(v, mode=a.mode, platform=a.platform)
    print(out)
    left = unsubstituted(out)
    if left:
        print(f"\n[render_prompt] WARNING unsubstituted placeholders: {left}", flush=True)
