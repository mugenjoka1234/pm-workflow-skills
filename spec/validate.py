#!/usr/bin/env python3
"""Validate ship-to-signal artifacts. Usage: validate.py <path>... Requires PyYAML."""
import json, re, sys
from pathlib import Path
import yaml

DIRECTIONS = {"up", "down", "not_down", "not_up"}
VERDICT_RE = re.compile(r"^\*\*VERDICT: (MOVED|FLAT|INCONCLUSIVE|DATA GAP)\*\*", re.M)
CITE_RE = re.compile(r"\(data/[^)]+\)")

def need(d, keys, errs, ctx):
    for k in keys:
        if k not in d:
            errs.append(f"{ctx}: missing required key '{k}'")

def check_tracking_plan(d, errs):
    need(d, ["spec_version", "project", "events"], errs, "tracking-plan")
    for e in d.get("events", []):
        need(e, ["name", "status", "triggers"], errs, f"event {e.get('name')}")
        if e.get("status") not in {"active", "deprecated", "proposed"}:
            errs.append(f"event {e.get('name')}: bad status '{e.get('status')}'")

def check_shipped_changes(d, errs):
    need(d, ["spec_version", "release_id", "window", "changes"], errs, "shipped-changes")
    for w in ("from_ref", "to_ref", "start", "end"):
        if w not in d.get("window", {}):
            errs.append(f"window: missing '{w}'")
    for c in d.get("changes", []):
        need(c, ["id", "summary", "type", "commits", "surfaces", "events_touched"], errs, f"change {c.get('id')}")
        if c.get("type") not in {"feature", "fix", "infra", "experiment"}:
            errs.append(f"change {c.get('id')}: bad type '{c.get('type')}'")
        for ev in c.get("events_touched", []):
            need(ev, ["name", "registered"], errs, f"change {c.get('id')} event")

def check_metric_proposals(d, errs):
    need(d, ["spec_version", "release_id", "proposals"], errs, "metric-proposals")
    for p in d.get("proposals", []):
        need(p, ["id", "change_id", "primary_metric", "expected_direction",
                 "window", "rationale", "data_requests"], errs, f"proposal {p.get('id')}")
        if p.get("expected_direction") not in DIRECTIONS:
            errs.append(f"proposal {p.get('id')}: bad expected_direction '{p.get('expected_direction')}'")
        need(p.get("primary_metric", {}), ["name", "definition"], errs, f"proposal {p.get('id')} primary_metric")

def check_data_request(d, errs):
    need(d, ["spec_version", "id", "proposal_id", "needs", "return_format", "status"], errs, "data-request")
    if d.get("status") not in {"open", "fulfilled"}:
        errs.append(f"data-request {d.get('id')}: bad status '{d.get('status')}'")
    need(d.get("needs", {}), ["grain", "columns", "window", "comparison"], errs, "needs")

def check_experiment(d, errs):
    need(d, ["spec_version", "id", "proposal_id", "hypothesis", "variants",
             "primary_metric", "power", "decision_rule"], errs, "experiment-proposal")
    need(d.get("power", {}), ["baseline_rate", "mde_relative", "alpha", "power",
                              "n_per_arm", "est_duration_days"], errs, "power")
    if len(d.get("variants", [])) < 2:
        errs.append("experiment-proposal: needs >=2 variants")

def check_readout(text, errs, baseline=False):
    sections = re.findall(r"^## .+$", text, re.M)
    if not sections:
        errs.append("readout/baseline: no '## <metric>' sections")
    if not CITE_RE.search(text):
        errs.append("readout/baseline: no (data/...) citation found")
    if not baseline:
        if not VERDICT_RE.search(text):
            errs.append("readout: no valid '**VERDICT: ...**' line (MOVED|FLAT|INCONCLUSIVE|DATA GAP)")
        if "Pre-registered direction:" not in text:
            errs.append("readout: missing 'Pre-registered direction:' line")
        if "Causal note:" not in text:
            errs.append("readout: missing 'Causal note:' line")

def check_report(text, errs):
    for h in ("Exec summary", "What shipped", "Expected vs observed", "Next actions", "Appendix"):
        if h.lower() not in text.lower():
            errs.append(f"report: missing section '{h}'")

def validate(path):
    p, errs = Path(path), []
    name = p.name
    try:
        if name.endswith(".json"):
            data = json.loads(p.read_text())
        elif name.endswith((".yaml", ".yml")):
            data = yaml.safe_load(p.read_text())
        else:
            data = p.read_text()
    except Exception as e:
        return [f"parse error: {e}"]
    # Check for pass-through types first
    # Suffix matching (not a full grammar) means e.g. not-a-report.md would route to
    # check_report; acceptable because pipeline artifacts use fixed canonical names.
    if name.endswith(".meta.yaml"): pass
    elif name.endswith(".csv"): pass
    elif name.endswith("-brief.md"): pass
    elif name.endswith("release-notes.md"): pass  # free-form prose artifact, no schema
    elif name.endswith("tracking-plan.yaml"): check_tracking_plan(data, errs)
    elif name.endswith("shipped-changes.json"): check_shipped_changes(data, errs)
    elif name.endswith("metric-proposals.yaml"): check_metric_proposals(data, errs)
    elif name.endswith((".yaml", ".yml")) and name.startswith(("dr-", "data-request")): check_data_request(data, errs)
    elif name.endswith((".yaml", ".yml")) and name.startswith(("exp-", "experiment-proposal")): check_experiment(data, errs)
    elif name.endswith("baseline.md"): check_readout(data, errs, baseline=True)
    elif name.endswith("readout.md"): check_readout(data, errs)
    elif name.endswith("report.md"): check_report(data, errs)
    else:
        errs.append("unknown artifact type (by filename)")
    return errs

def main(argv):
    failed = False
    for path in argv:
        errs = validate(path)
        if errs:
            failed = True
            for e in errs:
                print(f"{path}: {e}", file=sys.stderr)
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
