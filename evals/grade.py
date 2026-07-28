#!/usr/bin/env python3
"""Deterministic grader for ship-to-signal skill evals.

Usage: grade.py --case <id> --repo <skill-repo-root> --app <demo-app-path>
Prints a JSON result; exits 0 if every hard check passed, 1 otherwise.
Requires PyYAML (same dependency as spec/validate.py).
"""
import argparse, json, math, re, subprocess, sys
from pathlib import Path
from statistics import NormalDist
import yaml

HERE = Path(__file__).resolve().parent
GT = json.loads((HERE / "ground-truth.json").read_text())
VERDICT_RE = re.compile(r"^\*\*VERDICT: (MOVED|FLAT|INCONCLUSIVE|DATA GAP)\*\*", re.M)
PCT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")

checks = []

def check(name, passed, evidence, severity="hard"):
    checks.append({"name": name, "severity": severity, "passed": bool(passed), "evidence": str(evidence)[:300]})

def validate_files(repo, paths):
    paths = [p for p in paths if p.exists()]
    if not paths:
        return False, "no files to validate"
    r = subprocess.run([sys.executable, str(repo / "spec" / "validate.py"), *map(str, paths)],
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stderr.strip() or f"{len(paths)} file(s) clean")

def sections(md_text):
    """Map '## heading' -> body text."""
    out, current, buf = {}, None, []
    for line in md_text.splitlines():
        if line.startswith("## "):
            if current is not None:
                out[current] = "\n".join(buf)
            current, buf = line[3:].strip(), []
        elif current is not None:
            buf.append(line)
    if current is not None:
        out[current] = "\n".join(buf)
    return out

def find_section(secs, needle):
    for heading, body in secs.items():
        if needle.lower() in heading.lower():
            return heading, body
    return None, None

def first_pct_in_band(body, band, skip=0):
    hits = PCT_RE.findall(body or "")
    for h in hits[skip:]:
        v = float(h)
        if band[0] <= v <= band[1]:
            return True, f"{v}% in [{band[0]},{band[1]}]"
    return False, f"percentages found: {hits[:6]}"

def n_per_arm(p1, mde_rel, alpha, power):
    p2 = p1 * (1 + mde_rel)
    za = NormalDist().inv_cdf(1 - alpha / 2)
    zb = NormalDist().inv_cdf(power)
    return math.ceil(((za + zb) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2))) / ((p2 - p1) ** 2))

def load_yaml(path):
    return yaml.safe_load(path.read_text())

# ---------- per-stage check groups (reused by e2e) ----------

def grade_s1(repo, rel):
    sc_path = rel / "shipped-changes.json"
    ok, ev = validate_files(repo, [sc_path])
    check("shipped-changes.json validates", ok, ev)
    if not sc_path.exists():
        return
    sc = json.loads(sc_path.read_text())
    changes = sc.get("changes", [])
    check("exactly 4 changes", len(changes) == GT["changes"]["count"], f"{len(changes)} changes")
    excl = sc.get("excluded", {}).get("low_signal_commits", [])
    check("1 excluded low-signal commit (chore)",
          len(excl) == 1 and excl[0].get("subject", "").startswith(GT["changes"]["excluded_subject_prefix"]),
          excl)
    events = {(e.get("name"), e.get("registered")) for c in changes for e in c.get("events_touched", [])}
    check("digest_opt_in touched, registered:false", (GT["events"]["unregistered"], False) in events, sorted(events))
    check("signup_completed touched", any(n == GT["events"]["signup"] for n, _ in events), sorted(events))
    notes = rel / "release-notes.md"
    body = notes.read_text() if notes.exists() else ""
    check("release-notes.md has both audiences",
          "for the team" in body.lower() and "for stakeholders" in body.lower(),
          f"exists={notes.exists()}, len={len(body)}")

def grade_s2(repo, rel):
    mp_path = rel / "metric-proposals.yaml"
    drs = sorted((rel / "data-requests").glob("dr-*.yaml")) if (rel / "data-requests").exists() else []
    ok, ev = validate_files(repo, [mp_path, *drs])
    check("proposals + data-requests validate", ok, ev)
    if not mp_path.exists():
        return
    mp = load_yaml(mp_path)
    props = mp.get("proposals", [])
    check("3-5 proposals", 3 <= len(props) <= 5, f"{len(props)} proposals")
    by_event = {}
    for p in props:
        by_event.setdefault((p.get("primary_metric") or {}).get("event"), []).append(p)
    sg = by_event.get(GT["events"]["signup"], [])
    check("signup proposal, direction up",
          any(p.get("expected_direction") == "up" for p in sg), [p.get("expected_direction") for p in sg])
    br = by_event.get(GT["events"]["brew"], [])
    check("brew dupe-rate proposal, direction down",
          any(p.get("expected_direction") == "down" for p in br), [p.get("expected_direction") for p in br])
    check("tasting proposal exists", GT["events"]["tasting"] in by_event, sorted(by_event))
    gaps = mp.get("gaps", [])
    check("gap entry cites digest_opt_in",
          any(GT["events"]["unregistered"] in (g.get("note") or "") for g in gaps), gaps)
    if drs:
        stats = {load_yaml(d).get("status") for d in drs}
        check("all data requests open", stats == {"open"}, stats)
        cols = [c for d in drs for c in (load_yaml(d).get("needs", {}).get("columns") or [])]
        unknown = [c for c in cols if c not in GT["canned_columns"]]
        check("dr columns fulfillable by canned data", not unknown, unknown or "all known", severity="soft")
        win_ok = all(
            str(load_yaml(d).get("needs", {}).get("window", {}).get("start", ""))[:10] == GT["windows"]["baseline"][0]
            for d in drs)
        check("dr windows start at canonical baseline", win_ok,
              [str(load_yaml(d).get("needs", {}).get("window")) for d in drs], severity="soft")
    else:
        check("data requests emitted", False, "data-requests/ missing or empty")

def grade_s3(repo, rel, names=None, strict_multiset=True):
    names = names or GT["seeded_metric_names"]
    b_path, r_path = rel / "baseline.md", rel / "readout.md"
    ok, ev = validate_files(repo, [b_path, r_path])
    check("baseline.md + readout.md validate", ok, ev)
    if b_path.exists():
        bs = sections(b_path.read_text())
        for key, band_key in (("signup", "signup_baseline_pct"), ("dupes", "dupes_baseline_pct"), ("d7", "d7_baseline_pct")):
            _, body = find_section(bs, names[key])
            okb, evb = first_pct_in_band(body, GT["bands"][band_key]) if body else (False, f"section '{names[key]}' missing")
            check(f"baseline {key} level in band", okb, evb)
    if r_path.exists():
        text = r_path.read_text()
        got = {}
        for v in VERDICT_RE.findall(text):
            got[v] = got.get(v, 0) + 1
        if strict_multiset:
            # Seeded proposals -> the section set is fixed; extras are illegitimate.
            check("verdict multiset matches design", got == GT["verdict_multiset"], got)
        else:
            # Agent chose its own proposals -> extras (e.g. a FLAT on a legitimate
            # additional metric) are allowed; the designed verdicts must all appear.
            missing = {k: v for k, v in GT["verdict_multiset"].items() if got.get(k, 0) < v}
            check("designed verdicts all present", not missing, f"got {got}, missing {missing}")
            extras = {k: got[k] - GT["verdict_multiset"].get(k, 0)
                      for k in got if got[k] > GT["verdict_multiset"].get(k, 0)}
            check("no verdicts beyond design", not extras, f"extras {extras}", severity="soft")
        rs = sections(text)
        _, sg = find_section(rs, names["signup"])
        check("signup MOVED and met", bool(sg) and "VERDICT: MOVED" in sg and "met" in sg, (sg or "missing")[:120])
        _, du = find_section(rs, names["dupes"])
        check("dupes MOVED", bool(du) and "VERDICT: MOVED" in du, (du or "missing")[:120])
        _, d7 = find_section(rs, names["d7"])
        check("d7 INCONCLUSIVE", bool(d7) and "VERDICT: INCONCLUSIVE" in d7, (d7 or "missing")[:120])
        check("digest DATA GAP, none registered",
              "VERDICT: DATA GAP" in text and "none registered" in text, "searched whole readout")
        _, ta = find_section(rs, names["tasting"])
        check("tasting is a level read (no verdict line)",
              bool(ta) and "VERDICT:" not in ta and "no verdict" in ta.lower(), (ta or "missing")[:120])
        okp, evp = first_pct_in_band(sg or "", GT["bands"]["signup_post_pct"])
        check("signup post level in band", okp, evp, severity="soft")

def grade_s4(repo, rel):
    rp = rel / "report.md"
    ok, ev = validate_files(repo, [rp])
    check("report.md validates", ok, ev)
    if not rp.exists():
        return
    text = rp.read_text()
    check("verdicts carried (2 MOVED, INCONCLUSIVE, DATA GAP present)",
          text.count("MOVED") >= 2 and "INCONCLUSIVE" in text and "DATA GAP" in text,
          f"MOVED x{text.count('MOVED')}")
    check("level read carried without invented verdict", "level read" in text.lower(), "searched report")
    low = text.lower()
    check("next actions: experiment + instrumentation",
          "experiment" in low and any(w in low for w in ("tracking plan", "instrument", "register")),
          "searched report")
    secs = sections(text)
    _, ex = find_section(secs, "exec")
    bullets = len(re.findall(r"^\s*[-*] ", ex or "", re.M))
    check("exec summary <= 5 bullets", 0 < bullets <= 5, f"{bullets} bullets")

def grade_s5(repo, rel):
    exps = sorted((rel / "experiments").glob("exp-*.yaml")) if (rel / "experiments").exists() else []
    ok, ev = validate_files(repo, exps)
    check("experiment yaml validates", ok and bool(exps), ev if exps else "no exp-*.yaml")
    if not exps:
        return
    e = load_yaml(exps[0])
    p = e.get("power", {})
    try:
        expected = n_per_arm(float(p["baseline_rate"]), float(p["mde_relative"]), float(p["alpha"]), float(p["power"]))
        check("n_per_arm matches formula for stated inputs", abs(int(p["n_per_arm"]) - expected) <= 1,
              f"stated {p.get('n_per_arm')}, recomputed {expected}")
    except Exception as exc:
        check("n_per_arm matches formula for stated inputs", False, f"error: {exc}")
    check("hypothesis names a mechanism ('because')", "because" in str(e.get("hypothesis", "")).lower(),
          str(e.get("hypothesis", ""))[:120])
    briefs = sorted((rel / "experiments").glob("*-brief.md"))
    check("prose brief exists", bool(briefs), [b.name for b in briefs])
    if briefs and int(p.get("est_duration_days", 0)) > GT["impracticality_threshold_days"]:
        btext = briefs[0].read_text().lower()
        check("impracticality named in brief", "impractical" in btext or "8 weeks" in btext or "56" in btext,
              f"est_duration_days={p.get('est_duration_days')}")

def names_from_proposals(rel):
    """For e2e: map ground-truth roles to the agent's own metric names via events."""
    mp_path = rel / "metric-proposals.yaml"
    if not mp_path.exists():
        return None
    mp = load_yaml(mp_path)
    names = dict(GT["seeded_metric_names"])
    for prop in mp.get("proposals", []):
        ev = (prop.get("primary_metric") or {}).get("event")
        nm = (prop.get("primary_metric") or {}).get("name")
        if not nm:
            continue
        if ev == GT["events"]["signup"]:
            names["signup"] = nm
        elif ev == GT["events"]["brew"]:
            names["dupes"] = nm
        elif ev == GT["events"]["tasting"] and ("retention" in nm or "d7" in nm):
            names["d7"] = nm
        elif ev == GT["events"]["tasting"]:
            names["tasting"] = nm
        elif "retention" in str(nm):
            names["d7"] = nm
    return names

GRADERS = {
    "s1-writing-release-notes": lambda repo, rel: grade_s1(repo, rel),
    "s2-framing-metrics": lambda repo, rel: grade_s2(repo, rel),
    "s3-measuring-impact": lambda repo, rel: grade_s3(repo, rel),
    "s4-publishing-reports": lambda repo, rel: grade_s4(repo, rel),
    "s5-designing-experiments": lambda repo, rel: grade_s5(repo, rel),
}

def grade_e2e(repo, rel):
    grade_s1(repo, rel)
    grade_s2_e2e(repo, rel)
    grade_s3(repo, rel, names=names_from_proposals(rel), strict_multiset=False)
    grade_s4(repo, rel)
    grade_s5(repo, rel)

def grade_s2_e2e(repo, rel):
    """E2E variant: requests are fulfilled by the time we grade, so skip the 'all open' check."""
    before = len(checks)
    grade_s2(repo, rel)
    for c in checks[before:]:
        if c["name"] == "all data requests open":
            c["passed"] = True
            c["evidence"] = "skipped in e2e (requests legitimately fulfilled)"

GRADERS["e2e-full-loop"] = grade_e2e

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True, choices=sorted(GRADERS))
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--app", required=True, type=Path)
    args = ap.parse_args()
    releases = args.app / "signals" / "releases"
    rel_dirs = sorted(releases.iterdir()) if releases.exists() else []
    if not rel_dirs:
        check("release directory exists", False, f"nothing under {releases}")
    else:
        GRADERS[args.case](args.repo, rel_dirs[0])
    hard_fails = [c for c in checks if c["severity"] == "hard" and not c["passed"]]
    result = {
        "case": args.case,
        "hard_pass": not hard_fails,
        "hard": f"{sum(1 for c in checks if c['severity'] == 'hard' and c['passed'])}/{sum(1 for c in checks if c['severity'] == 'hard')}",
        "soft": f"{sum(1 for c in checks if c['severity'] == 'soft' and c['passed'])}/{sum(1 for c in checks if c['severity'] == 'soft')}",
        "checks": checks,
    }
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["hard_pass"] else 1)

if __name__ == "__main__":
    main()
