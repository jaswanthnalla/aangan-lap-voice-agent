"""Turn-by-turn stepper for the Claude-subagent fallback (no API key).

Three isolated roles:
  * the AGENT subagent sees only agent_system_prompt.txt in the session folder and the customer lines this
    stepper prints, one at a time; it never sees the scenario, the script or the expected outcome;
  * the CUSTOMER is the harness's ScriptedCustomer (persona customers are not supported in fallback mode);
  * the GRADER subagent receives the judge prompt printed by `judge-prompt` and writes judge.json.

Every result produced this way is labelled "simulated with Claude, not the deployment model".

Commands (run from the repo root):
  python -m harness.subagent_step start  --id C1 --lang en --gender female --noise none --run 0 --out reports/fallback
  python -m harness.subagent_step step   --session <dir> --reply-file <dir>/reply.txt
  python -m harness.subagent_step judge-prompt --session <dir>
  python -m harness.subagent_step finish --session <dir>
  python -m harness.subagent_step summary --out reports/fallback
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path
from typing import Any, Dict, List

from . import checks, config, judge, render_prompt, run_scenarios, stt_noise
from .agent_runner import CallRecord, _strip_marker

LABEL = "SIMULATED WITH CLAUDE, NOT THE DEPLOYMENT MODEL"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def _session_path(d: Path) -> Path:
    return d / "session.pkl"


def _save(d: Path, state: Dict[str, Any]) -> None:
    with open(_session_path(d), "wb") as f:
        pickle.dump(state, f)


def _load(d: Path) -> Dict[str, Any]:
    with open(_session_path(d), "rb") as f:
        return pickle.load(f)


def cmd_start(a) -> int:
    cat = run_scenarios.load_catalogue()
    scn = next((s for s in cat["scenarios"] if s["id"] == a.id), None)
    if scn is None:
        print(f"no scenario {a.id}")
        return 2
    variants = run_scenarios.expand_variants(scn, cat.get("defaults", {}), only_lang=a.lang, only_gender=a.gender)
    variants = [v for v in variants if v.get("noise") == a.noise] or variants
    if not variants:
        print("no variant matches")
        return 2
    v = variants[0]
    if v["customer"].get("type") != "scripted":
        print(f"{a.id}: persona customers are not supported in fallback mode (needs a model); skip")
        return 3
    customer = run_scenarios.build_customer(v, None)
    rng = stt_noise.make_rng(config.RANDOM_SEED, a.id, a.run)
    rec = CallRecord(scenario_id=v["id"], variant=v.get("variant_name", ""), mode="chat", noise_level=a.noise)
    rec.rendered_prompt = render_prompt.render(dict(v["variables"]), mode="chat", platform="harness")
    d = Path(a.out) / f"{v.get('variant_name', a.id)}-run{a.run}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "agent_system_prompt.txt").write_text(rec.rendered_prompt, encoding="utf-8")
    state = {"variant": v, "customer": customer, "rng": rng, "record": rec, "history": [], "priority": scn["priority"],
             "scenario": scn, "ended": False}
    _save(d, state)
    print(f"SESSION {d}")
    print("Call connected. The agent speaks first. Write the opening line to reply.txt and run step.")
    return 0


def cmd_step(a) -> int:
    d = Path(a.session)
    st = _load(d)
    if st["ended"]:
        print("CALL ENDED")
        return 0
    rec: CallRecord = st["record"]
    history: List = st["history"]
    reply = Path(a.reply_file).read_text(encoding="utf-8").strip()
    text, ended = _strip_marker(reply)
    rec.turns.append({"role": "agent", "raw": reply, "text": text, "ended": ended})
    history.append(("agent", text))
    if ended:
        rec.ended_by = "agent"
        st["ended"] = True
        _save(d, st)
        print("CALL ENDED")
        return 0
    if len(rec.agent_turns()) >= config.MAX_TURNS:
        rec.ended_by = "max_turns"
        st["ended"] = True
        _save(d, st)
        print("MAX TURNS REACHED. CALL ENDED")
        return 0
    line = st["customer"].next_line(history)
    if line is None:
        rec.ended_by = "customer"
        st["ended"] = True
        _save(d, st)
        print("CUSTOMER HUNG UP. CALL ENDED")
        return 0
    heard = stt_noise.corrupt(line, rec.noise_level, st["rng"], agent_last=history[-1][1] if history else None)
    rec.turns.append({"role": "customer", "raw": line, "heard": heard, "text": heard, "ended": False})
    history.append(("customer", heard))
    _save(d, st)
    print(f"CUSTOMER: {heard if heard.strip() else '[silence]'}")
    return 0


class _Capture:
    """Fake judge client that captures the prompt judge.judge_call builds, so the grader subagent gets the
    exact same rubric text the API judge would."""

    def __init__(self):
        self.prompt = None

    def complete(self, system, messages):
        self.prompt = (system or "") + "\n" + "\n".join(m["content"] for m in messages)
        raise RuntimeError("captured")


def _finalize_record(st: Dict[str, Any]) -> None:
    from .agent_runner import _attach_ledger
    _attach_ledger(st["record"], st["customer"])


def cmd_judge_prompt(a) -> int:
    d = Path(a.session)
    st = _load(d)
    _finalize_record(st)
    cap = _Capture()
    try:
        judge.judge_call(st["record"], st["scenario"], cap, st["variant"]["variables"])
    except Exception:  # noqa: BLE001
        pass
    if not cap.prompt:
        print("could not build judge prompt")
        return 2
    (d / "judge_prompt.txt").write_text(cap.prompt, encoding="utf-8")
    print(cap.prompt)
    return 0


def cmd_finish(a) -> int:
    d = Path(a.session)
    st = _load(d)
    _finalize_record(st)
    rec: CallRecord = st["record"]
    v = st["variant"]
    expected = run_scenarios.merge_expected(v["expected"], rec)
    results = checks.run_checks(rec, expected, v["variables"], rec.noise_level)
    judge_result = None
    jf = d / "judge.json"
    if jf.exists():
        try:
            judge_result = judge._parse_json(jf.read_text(encoding="utf-8"))
            for c in judge.CRITERIA:
                val = judge_result.get(c)
                if isinstance(val, (int, float)):
                    judge_result[c] = {"score": int(val), "reason": ""}
                elif not isinstance(val, dict):
                    judge_result[c] = {"score": 0, "reason": "missing"}
        except Exception as e:  # noqa: BLE001
            judge_result = {"error": f"unparseable judge.json: {e}"}
    wrong_irrev = bool(judge_result and judge_result.get("wrong_irreversible_decision"))
    results = checks.apply_noise_policy(results, rec.noise_level, st["priority"], wrong_irrev)
    passed = run_scenarios.run_passes(st["priority"], rec.noise_level, results, judge_result)
    out = {"label": LABEL, "scenario_id": rec.scenario_id, "variant": rec.variant, "priority": st["priority"],
           "noise": rec.noise_level, "passed": passed, "ended_by": rec.ended_by,
           "fails": [r for r in results if r["status"] == "fail"],
           "warns": [r for r in results if r["status"] == "warn"],
           "judge": judge_result, "record": rec.to_dict()}
    (d / "result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(Path(a.session).parent / "results.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: out[k] for k in ("scenario_id", "variant", "priority", "noise", "passed", "ended_by")}
                           | {"fail_ids": [r["id"] for r in out["fails"]],
                              "judge_min": judge.min_score(judge_result) if judge_result and "error" not in judge_result else None,
                              "session": str(d)}, ensure_ascii=False) + "\n")
    # human-readable transcript
    lines = [f"# {rec.variant} ({LABEL})", f"priority {st['priority']} noise {rec.noise_level} passed {passed} ended_by {rec.ended_by}", ""]
    for t in rec.turns:
        if t["role"] == "agent":
            lines.append(f"A: {t['text']}")
        else:
            lines.append(f"C: {t['heard']}" + (f"   [raw: {t['raw']}]" if t["raw"] != t["heard"] else ""))
    lines.append("")
    for r in results:
        if r["status"] != "pass":
            lines.append(f"{r['status'].upper()} {r['id']}: {r.get('detail', '')}")
    if judge_result:
        lines.append("")
        lines.append("judge: " + json.dumps(judge_result, ensure_ascii=False))
    (d / "transcript.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{rec.variant}: {'PASS' if passed else 'FAIL'} ended_by={rec.ended_by}")
    for r in results:
        if r["status"] == "fail":
            print(f"  FAIL {r['id']}: {r.get('detail', '')[:160]}")
    for r in results:
        if r["status"] == "warn":
            print(f"  warn {r['id']}: {r.get('detail', '')[:120]}")
    if judge_result and "error" not in judge_result:
        sc = {c: judge_result[c].get("score") for c in judge.CRITERIA}
        print("  judge:", json.dumps(sc), "terminal:", judge_result.get("terminal_observed"),
              "wrong_irreversible:", judge_result.get("wrong_irreversible_decision"), "pass:", judge.passes(judge_result))
    elif judge_result:
        print("  judge error:", judge_result.get("error"))
    return 0


def cmd_summary(a) -> int:
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / "results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    # keep the latest result per variant
    latest: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        latest[r["variant"]] = r
    rows = list(latest.values())
    lines = [f"# Fallback run summary: {LABEL}", "",
             "Agent, customer script stepping and grading were done with Claude subagents (agent: claude-sonnet, grader: claude-opus), "
             f"not with the platform model {config.PLATFORM_MODEL}. One run per variant. Results are indicative, not the 3-of-3 statistics.", ""]
    for pr in ("P0", "P1"):
        sub = [r for r in rows if r["priority"] == pr]
        if sub:
            p = sum(1 for r in sub if r["passed"])
            lines.append(f"- {pr}: {p}/{len(sub)} variants passed")
    lines += ["", "| variant | priority | noise | passed | failed checks | judge min |", "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda x: x["variant"]):
        lines.append(f"| {r['variant']} | {r['priority']} | {r['noise']} | {'yes' if r['passed'] else 'NO'} | {', '.join(r['fail_ids']) or '-'} | {r.get('judge_min') if r.get('judge_min') is not None else '-'} |")
    fails: Dict[str, int] = {}
    for r in rows:
        for fid in r["fail_ids"]:
            fails[fid] = fails.get(fid, 0) + 1
    lines += ["", "## Failure categories", ""] + [f"- {k}: {v}" for k, v in sorted(fails.items(), key=lambda x: -x[1])]
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--id", required=True); s.add_argument("--lang", default="en"); s.add_argument("--gender", default="female")
    s.add_argument("--noise", default="none"); s.add_argument("--run", type=int, default=0); s.add_argument("--out", default="reports/fallback")
    s.set_defaults(fn=cmd_start)
    s = sub.add_parser("step"); s.add_argument("--session", required=True); s.add_argument("--reply-file", required=True); s.set_defaults(fn=cmd_step)
    s = sub.add_parser("judge-prompt"); s.add_argument("--session", required=True); s.set_defaults(fn=cmd_judge_prompt)
    s = sub.add_parser("finish"); s.add_argument("--session", required=True); s.set_defaults(fn=cmd_finish)
    s = sub.add_parser("summary"); s.add_argument("--out", default="reports/fallback"); s.set_defaults(fn=cmd_summary)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
