"""Subagent fallback (no API key) and transcript import.

  python -m harness.subagent_bundle --ids C1,D14 --out reports/bundles
      writes one folder per scenario variant: agent_system_prompt.txt (what the agent subagent sees),
      customer_brief.txt (what the customer subagent sees), expected.json (grader only), README.md.

  python -m harness.subagent_bundle --import path/to/transcript.json
      runs the deterministic checks on a hand-collected transcript:
      {"variables": {...}, "noise_level": "none", "expected": {...}, "priority": "P0",
       "turns": [{"role": "agent"|"customer", "text": "...", "ended": false}]}

All results produced this way are labelled "simulated with Claude, not the deployment model".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import checks, config, render_prompt
from .agent_runner import CallRecord
from .run_scenarios import expand_variants, load_catalogue, _per_lang

LABEL = "simulated with Claude, not the deployment model"

README = f"""# Subagent fallback bundle

Label every result from this bundle: **{LABEL}**.

Three isolated roles, run as separate Claude subagents from Claude Code:
1. Agent subagent: sees ONLY agent_system_prompt.txt as its system prompt and the dialogue so far.
   It replies one turn at a time and appends {config.END_CALL_MARKER} when the call should end.
2. Customer subagent: sees ONLY customer_brief.txt and the dialogue. It never sees the system prompt,
   the spec or expected.json.
3. Grader subagent: sees the finished transcript, expected.json and the judge rubric; never the system prompt.

Collect the transcript as transcript.json (see module docstring) and run
`python -m harness.subagent_bundle --import <folder>/transcript.json` for the deterministic checks.
"""


def write_bundles(variants, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for v in variants:
        d = out / v["variant_name"]
        d.mkdir(exist_ok=True)
        (d / "agent_system_prompt.txt").write_text(render_prompt.render(v["variables"], mode="chat", platform="harness"),
                                                   encoding="utf-8")
        c = v["customer"]
        if c.get("type", "scripted") == "scripted":
            script = _per_lang(c.get("script"), v["language"]) or []
            brief = ["You are the customer. Say these lines in order, one per turn, as a real person would. ",
                     "Answer a confirmation question with yes/haan ji, then continue. After the last line say 'okay thank you' and stop.",
                     ""] + [f"{i + 1}. {s if isinstance(s, str) else s.get('say')}" for i, s in enumerate(script)]
            slots = {}
            for i, st in enumerate(script):
                if isinstance(st, dict):
                    for sl in st.get("slots", []) or []:
                        slots.setdefault(sl, i)
            v = dict(v); v["expected"] = dict(v["expected"]); v["expected"].setdefault("slots_given", slots)
            v["expected"].setdefault("identity_confirmed_turn", c.get("identity_confirmed_step", 0))
        else:
            brief = ["You are the customer described below. Reveal facts only when relevant. Reply HANGUP when the call is over.",
                     "", json.dumps(c.get("persona", {}), ensure_ascii=False, indent=2)]
        brief.insert(0, f"Language: {v['variables']['language_to_speak']}. Noise level to imitate: {v['noise']}.")
        (d / "customer_brief.txt").write_text("\n".join(brief), encoding="utf-8")
        (d / "expected.json").write_text(json.dumps({"id": v["id"], "priority": v["priority"], "title": v["title"],
                                                     "situation": v["situation"], "expected_behaviour": v["expected_behaviour"],
                                                     "expected": v["expected"], "variables": v["variables"],
                                                     "noise_level": v["noise"], "label": LABEL}, ensure_ascii=False, indent=2),
                                         encoding="utf-8")
    (out / "README.md").write_text(README, encoding="utf-8")
    print(f"wrote {len(variants)} bundles to {out}")


def import_transcript(path: Path) -> int:
    data = json.loads(path.read_text(encoding="utf-8"))
    rec = CallRecord(scenario_id=data.get("id", path.stem), variant=data.get("variant", ""), mode="subagent",
                     noise_level=data.get("noise_level", "none"))
    for t in data["turns"]:
        role = t["role"]
        text = t.get("text", "")
        ended = bool(t.get("ended")) or config.END_CALL_MARKER in text
        text = text.replace(config.END_CALL_MARKER, "").strip()
        if role == "agent":
            rec.turns.append({"role": "agent", "raw": t.get("text", ""), "text": text, "ended": ended})
        else:
            rec.turns.append({"role": "customer", "raw": t.get("raw", text), "heard": text, "text": text, "ended": False})
    rec.ended_by = "agent" if any(t.get("ended") for t in rec.turns) else "customer"
    variables = dict(config.DEFAULT_VARIABLES)
    variables.update(data.get("variables", {}))
    results = checks.run_checks(rec, data.get("expected", {}), variables, rec.noise_level)
    if rec.noise_level == "high" and data.get("priority") == "P0":
        results = checks.apply_noise_policy(results, "high", "P0", data.get("wrong_irreversible_decision"))
    ok, n_fail, n_warn = checks.summarise(results)
    print(f"[{LABEL}] {path.name}: {'PASS' if ok else 'FAIL'} ({n_fail} fail, {n_warn} warn)")
    for r in results:
        if r["status"] != "pass":
            print(f"  {r['status'].upper():4} {r['id']}" + (f" (turn {r['turn']})" if r.get("turn") is not None else "") + f": {r['detail']}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids")
    ap.add_argument("--priority")
    ap.add_argument("--noise", choices=["none", "low", "high"])
    ap.add_argument("--language", choices=["en", "hi"])
    ap.add_argument("--gender", choices=["female", "male"])
    ap.add_argument("--out", default=str(config.REPORTS_DIR / "bundles"))
    ap.add_argument("--import", dest="import_path")
    a = ap.parse_args(argv)
    if a.import_path:
        return import_transcript(Path(a.import_path))
    cat = load_catalogue()
    ids = set(a.ids.split(",")) if a.ids else None
    variants = []
    for scn in cat["scenarios"]:
        if ids and scn["id"] not in ids:
            continue
        if a.priority and scn.get("priority") != a.priority:
            continue
        variants += expand_variants(scn, cat["defaults"], a.language, a.gender, a.noise)
    if not variants:
        print("no scenarios matched", file=sys.stderr)
        return 2
    write_bundles(variants, Path(a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
