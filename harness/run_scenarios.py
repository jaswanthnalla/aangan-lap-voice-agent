"""Run the scenario catalogue against the system prompt and write a report.

Usage (from the repo root):
  python -m harness.run_scenarios --estimate
  python -m harness.run_scenarios --priority P0 --noise none
  python -m harness.run_scenarios --ids C1,D14 --runs 3 --mode chat
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

import yaml

from . import agent_runner, checks, config, judge, stt_noise
from .customer_sim import PersonaCustomer, ScriptedCustomer

LANG_NAME = {"en": "English", "hi": "Hindi"}
GENDER_LABEL = {"female": "Female", "male": "Male"}

TURNS_PER_CALL = 9
PROMPT_TOKENS_PER_TURN = 5500
OUTPUT_TOKENS_PER_TURN = 60
CUSTOMER_TOKENS_PER_TURN = 900
JUDGE_TOKENS = 3500


def load_catalogue(path: Path = config.SCENARIOS_PATH) -> Dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data.setdefault("defaults", {})
    data["defaults"].setdefault("runs", config.N_RUNS)
    data["defaults"].setdefault("noise", ["none", "low", "high"])
    data["defaults"].setdefault("noise_by_priority", {"P0": ["none", "low", "high"], "P1": ["none"], "P2": ["none"]})
    data["defaults"].setdefault("mode", "chat")
    return data


def _per_lang(value, lang):
    if isinstance(value, dict) and ("en" in value or "hi" in value):
        return value.get(lang, value.get("en"))
    return value


def expand_variants(scn: Dict[str, Any], defaults: Dict[str, Any], only_lang=None, only_gender=None,
                    only_noise=None) -> List[Dict[str, Any]]:
    langs = scn.get("languages") or ["en"]
    g = scn.get("agent_gender", "female")
    genders = ["female", "male"] if g == "both" else [g]
    by_priority = defaults.get("noise_by_priority", {})
    noises = scn.get("noise") or by_priority.get(scn.get("priority", "P1")) or defaults["noise"]
    variants = []
    for lang in langs:
        if only_lang and lang != only_lang:
            continue
        for gender in genders:
            if only_gender and gender != only_gender:
                continue
            for noise in noises:
                if only_noise and noise != only_noise:
                    continue
                variables = dict(config.DEFAULT_VARIABLES)
                variables.update({k: ("" if v is None else str(_per_lang(v, lang))) for k, v in (scn.get("variables") or {}).items()})
                variables["language_to_speak"] = LANG_NAME.get(lang, lang)
                variables["agent_gender"] = GENDER_LABEL.get(gender, gender)
                variables["agent_name"] = config.AGENT_NAMES.get(gender, variables["agent_name"])
                fm = scn.get("first_message")
                variants.append({
                    "id": scn["id"], "priority": scn.get("priority", "P1"), "title": scn.get("title", ""),
                    "situation": scn.get("situation", ""), "expected_behaviour": scn.get("expected_behaviour", ""),
                    "language": lang, "gender": gender, "noise": noise,
                    "variant_name": f"{scn['id']}-{lang}-{gender}-{noise}",
                    "variables": variables, "first_message": _per_lang(fm, lang) if fm else None,
                    "customer": scn["customer"], "expected": scn.get("expected", {}) or {},
                })
    return variants


def merge_expected(expected: Dict[str, Any], record) -> Dict[str, Any]:
    """Scripted customers derive slot timing and identity turn from step annotations; those win.
    Persona customers keep the YAML values (slots_given may carry null indices: timing checks skip)."""
    merged = dict(expected or {})
    if getattr(record, "has_script_ledger", False):
        merged["slots_given"] = dict(record.slots_given or {})
        merged["identity_confirmed_turn"] = record.identity_confirmed_turn
    return merged


def build_customer(variant: Dict[str, Any], customer_client):
    c = variant["customer"]
    lang = variant["language"]
    if c.get("type", "scripted") == "scripted":
        script = _per_lang(c.get("script"), lang)
        if script is None:
            raise ValueError(f"{variant['id']}: no script for language {lang}")
        ics = c.get("identity_confirmed_step", 0)
        return ScriptedCustomer(list(script), language=lang, identity_confirmed_step=ics)
    persona = dict(c.get("persona") or {})
    return PersonaCustomer(persona, customer_client, language=lang)


def run_passes(priority: str, noise: str, check_results, judge_result) -> bool:
    wrong = None if not judge_result or "error" in judge_result else bool(judge_result.get("wrong_irreversible_decision"))
    if noise == "high" and priority == "P0":
        adjusted = checks.apply_noise_policy(check_results, noise, priority, wrong)
        ok, n_fail, _ = checks.summarise(adjusted)
        return ok and wrong is not True
    ok, _, _ = checks.summarise(check_results)
    return ok and judge.passes(judge_result or {})


def estimate(variants: List[Dict[str, Any]], runs: int) -> str:
    n_calls = len(variants) * runs
    agent_in = n_calls * TURNS_PER_CALL * PROMPT_TOKENS_PER_TURN
    agent_out = n_calls * TURNS_PER_CALL * OUTPUT_TOKENS_PER_TURN
    n_persona = sum(1 for v in variants if v["customer"].get("type") == "persona") * runs
    cust_in = n_persona * TURNS_PER_CALL * CUSTOMER_TOKENS_PER_TURN
    cust_out = n_persona * TURNS_PER_CALL * 40
    judge_in = n_calls * JUDGE_TOKENS
    judge_out = n_calls * 250

    def cost(model, i, o):
        pi, po = config.PRICE_PER_M.get(model, (1.0, 4.0))
        return i / 1e6 * pi + o / 1e6 * po

    total = cost(config.AGENT_MODEL, agent_in, agent_out) + cost(config.CUSTOMER_MODEL, cust_in, cust_out) + \
        cost(config.JUDGE_MODEL, judge_in, judge_out)
    lines = [
        "COST CHECKPOINT (estimate, no model called)",
        f"  variants: {len(variants)}   runs each: {runs}   simulated calls: {n_calls}",
        f"  agent model {config.AGENT_MODEL}: ~{agent_in:,} input + ~{agent_out:,} output tokens",
        f"  customer model {config.CUSTOMER_MODEL}: ~{cust_in:,} input + ~{cust_out:,} output tokens ({n_persona} persona calls)",
        f"  judge model {config.JUDGE_MODEL}: ~{judge_in:,} input + ~{judge_out:,} output tokens",
        f"  estimated cost: about ${total:,.2f} USD at list prices in config.PRICE_PER_M",
        f"  {config.model_parity_note()}",
    ]
    return "\n".join(lines)


def write_transcript(path: Path, variant, record, check_results, judge_result, passed: bool):
    lines = [f"# {variant['variant_name']}  (SIMULATED, not a live call)", "",
             f"Result: {'PASS' if passed else 'FAIL'}  | priority {variant['priority']} | mode {record.mode} | noise {record.noise_level} | ended_by {record.ended_by}",
             f"Title: {variant['title']}", f"Situation: {variant['situation']}", f"Expected: {variant['expected_behaviour']}",
             "", "## Transcript", ""]
    for t in record.turns:
        if t["role"] == "agent":
            lines.append(f"AGENT: {t['text']}" + ("   <END_CALL>" if t.get("ended") else ""))
        else:
            if t.get("raw") != t.get("heard"):
                lines.append(f"CUSTOMER (said):  {t.get('raw')}")
                lines.append(f"CUSTOMER (heard): {t.get('heard')}")
            else:
                lines.append(f"CUSTOMER: {t.get('raw')}")
    lines += ["", "## Deterministic checks", ""]
    for r in check_results:
        lines.append(f"- {r['status'].upper():4} {r['id']}" + (f" (turn {r['turn']})" if r.get('turn') is not None else "") +
                     (f": {r['detail']}" if r.get("detail") else ""))
    lines += ["", "## Judge (LLM, not ground truth)", "", "```json", json.dumps(judge_result, ensure_ascii=False, indent=2), "```", ""]
    if record.error:
        lines += ["## Runtime error", "", record.error, ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids")
    ap.add_argument("--priority")
    ap.add_argument("--noise", choices=stt_noise.LEVELS)
    ap.add_argument("--language", choices=["en", "hi"])
    ap.add_argument("--gender", choices=["female", "male"])
    ap.add_argument("--mode", choices=["chat", "history_in_prompt"])
    ap.add_argument("--runs", type=int)
    ap.add_argument("--provider", default=config.PROVIDER)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--label", default="")
    a = ap.parse_args(argv)

    cat = load_catalogue()
    runs = a.runs or int(cat["defaults"]["runs"])
    mode = a.mode or cat["defaults"]["mode"]
    ids = set(a.ids.split(",")) if a.ids else None
    variants: List[Dict[str, Any]] = []
    for scn in cat["scenarios"]:
        if ids and scn["id"] not in ids:
            continue
        if a.priority and scn.get("priority") != a.priority:
            continue
        variants += expand_variants(scn, cat["defaults"], a.language, a.gender, a.noise)
    if not variants:
        print("no scenarios matched", file=sys.stderr)
        return 2

    if a.estimate:
        print(estimate(variants, runs))
        return 0

    if a.provider == "subagent" or not config.have_key():
        print("No API key for provider", a.provider, "- create .env from .env.example, or use the no-key fallback `python -m harness.subagent_step` (see README and AGENTS.md).",
              file=sys.stderr)
        return 3

    agent_client = agent_runner.make_client(a.provider, config.AGENT_MODEL, config.AGENT_TEMPERATURE, config.AGENT_MAX_TOKENS)
    customer_client = agent_runner.make_client(a.provider, config.CUSTOMER_MODEL, config.CUSTOMER_TEMPERATURE, 160)
    judge_client = None if a.no_judge else agent_runner.make_client(a.provider, config.JUDGE_MODEL, config.JUDGE_TEMPERATURE, 900)

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + (f"-{a.label}" if a.label else "")
    out_dir = config.REPORTS_DIR / stamp
    (out_dir / "transcripts").mkdir(parents=True, exist_ok=True)

    results: List[Dict[str, Any]] = []
    for v in variants:
        for k in range(runs):
            rng = stt_noise.make_rng(config.RANDOM_SEED, v["variant_name"], k)
            customer = build_customer(v, customer_client)
            record = agent_runner.run_call(v, customer, agent_client, v["noise"], rng, mode=mode)
            expected = merge_expected(v["expected"], record)
            check_results = checks.run_checks(record, expected, v["variables"], v["noise"])
            judge_result = judge.judge_call(record, v, judge_client, v["variables"]) if judge_client else {}
            passed = run_passes(v["priority"], v["noise"], check_results, judge_result)
            shown = checks.apply_noise_policy(check_results, v["noise"], v["priority"],
                                              None if not judge_result or "error" in judge_result else judge_result.get("wrong_irreversible_decision")) \
                if v["noise"] == "high" and v["priority"] == "P0" else check_results
            tpath = out_dir / "transcripts" / f"{v['variant_name']}-run{k + 1}.md"
            write_transcript(tpath, v, record, shown, judge_result, passed)
            failed_ids = sorted({r["id"] for r in shown if r["status"] == "fail"})
            results.append({"variant": v["variant_name"], "id": v["id"], "priority": v["priority"], "language": v["language"],
                            "gender": v["gender"], "noise": v["noise"], "run": k + 1, "passed": passed,
                            "failed_checks": failed_ids, "judge_min": judge.min_score(judge_result) if judge_result else None,
                            "judge": judge_result, "usage": record.usage, "ended_by": record.ended_by,
                            "transcript": str(tpath.relative_to(config.REPORTS_DIR)), "error": record.error})
            print(f"{'PASS' if passed else 'FAIL'} {v['variant_name']} run{k + 1} {failed_ids}", flush=True)

    write_summary(out_dir, results, mode, a.provider, variants, runs)
    (out_dir / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nreport: {out_dir / 'summary.md'}")
    return 0


def write_summary(out_dir: Path, results: List[Dict[str, Any]], mode: str, provider: str, variants, runs: int):
    by_variant: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in results:
        by_variant[r["variant"]].append(r)
    lines = [f"# Simulated run {out_dir.name}", "", f"**{config.model_parity_note()}**", "",
             "**SIMULATED RESULTS (not live calls).** Every transcript here was produced by a simulated customer and a "
             "simulated speech-to-text noise model. Nothing here is a recording or a live-call finding.", "",
             f"provider: {provider} | agent model: {config.AGENT_MODEL} | temperature: {config.AGENT_TEMPERATURE} | "
             f"customer model: {config.CUSTOMER_MODEL} | judge model: {config.JUDGE_MODEL} | mode: {mode} | runs per variant: {runs}",
             "", "Pass rule: none/low noise = all deterministic checks pass and judge passes (rule exactness 4+, others 3+). "
             "High noise (P0) = no wrong irreversible decision; other checks downgraded to warnings except the always-fail set.",
             "", "| id | P | lang | gender | noise | passed | failed checks | judge min |", "|---|---|---|---|---|---|---|---|"]
    for name, rs in by_variant.items():
        r0 = rs[0]
        n_pass = sum(1 for r in rs if r["passed"])
        failed = sorted({c for r in rs for c in r["failed_checks"]})
        jmin = min((r["judge_min"] for r in rs if r["judge_min"] is not None), default="-")
        lines.append(f"| {r0['id']} | {r0['priority']} | {r0['language']} | {r0['gender']} | {r0['noise']} | {n_pass}/{len(rs)} | "
                     f"{', '.join(failed) or '-'} | {jmin} |")
    lines += ["", "## Pass rates", ""]
    for p in ("P0", "P1", "P2"):
        rs = [r for r in results if r["priority"] == p]
        if not rs:
            continue
        vs = {r["variant"] for r in rs}
        full = sum(1 for v in vs if all(r["passed"] for r in results if r["variant"] == v))
        lines.append(f"- {p}: {sum(1 for r in rs if r['passed'])}/{len(rs)} runs passed; {full}/{len(vs)} variants passed every run")
    cats = Counter(c for r in results for c in r["failed_checks"])
    lines += ["", "## Failure categories (check ids that failed, with counts)", ""]
    lines += [f"- {c}: {n}" for c, n in cats.most_common()] or ["- none"]
    failed_runs = [r for r in results if not r["passed"]]
    lines += ["", "## Failed runs", ""]
    lines += [f"- {r['variant']} run{r['run']}: {', '.join(r['failed_checks']) or 'judge'} -> {r['transcript']}" for r in failed_runs] or ["- none"]
    tot_in = sum(r["usage"].get("input", 0) for r in results)
    tot_out = sum(r["usage"].get("output", 0) for r in results)
    lines += ["", f"Agent tokens used: {tot_in:,} input, {tot_out:,} output across {len(results)} calls.", ""]
    (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
