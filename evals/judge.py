#!/usr/bin/env python3
"""Cross-family LLM judge for ship-to-signal eval artifacts.

One model APPLIES the skills (the executor, in run.sh); this script has the
OTHER family's model EVALUATE the resulting artifacts qualitatively — the
dimensions the deterministic grader can't check. Scores are informational:
this never gates a case (use --min-overall to make it gate).

Usage: judge.py --app <demo-app-or-signals-parent> --judge claude|gemini
                [--model NAME] [--out FILE] [--min-overall N]
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUBRIC = (HERE / "judge-rubric.md").read_text()
ARTIFACTS = ["release-notes.md", "metric-proposals.yaml", "baseline.md",
             "readout.md", "report.md"]
CHAR_CAP = 9000  # per artifact; keeps the judge prompt bounded

def collect(app: Path) -> str:
    releases = app / "signals" / "releases"
    rel_dirs = sorted(releases.iterdir()) if releases.exists() else []
    if not rel_dirs:
        sys.exit(f"no release dir under {releases}")
    rel = rel_dirs[0]
    parts = []
    for name in ARTIFACTS:
        p = rel / name
        if p.exists():
            body = p.read_text()[:CHAR_CAP]
            parts.append(f"===== {name} =====\n{body}")
    for brief in sorted(rel.glob("experiments/*-brief.md")):
        parts.append(f"===== experiments/{brief.name} =====\n{brief.read_text()[:CHAR_CAP]}")
    if not parts:
        sys.exit(f"no artifacts found in {rel}")
    return "\n\n".join(parts)

def call_judge(judge: str, model: str, prompt: str) -> str:
    if judge == "claude":
        r = subprocess.run(
            ["claude", "-p", prompt, "--model", model, "--max-turns", "3",
             "--output-format", "json"],
            capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(f"claude judge failed: {r.stderr[-400:]}")
        return str(json.loads(r.stdout).get("result", ""))
    if judge == "gemini":
        env = dict(os.environ, GEMINI_CLI_TRUST_WORKSPACE="true")
        if not env.get("GEMINI_API_KEY"):
            project = env.get("GOOGLE_CLOUD_PROJECT") or subprocess.run(
                ["gcloud", "config", "get-value", "project"],
                capture_output=True, text=True).stdout.strip()
            if not project:
                raise RuntimeError("gemini judge needs GEMINI_API_KEY or a gcloud project")
            env.update(GOOGLE_GENAI_USE_VERTEXAI="true", GOOGLE_CLOUD_PROJECT=project,
                       GOOGLE_CLOUD_LOCATION=env.get("EVAL_GEMINI_LOCATION", "global"))
        r = subprocess.run(["gemini", "-m", model, "-p", prompt],
                           capture_output=True, text=True, env=env, timeout=600, cwd="/tmp")
        if r.returncode != 0:
            raise RuntimeError(f"gemini judge failed: {r.stderr[-400:]}")
        return r.stdout
    raise RuntimeError(f"unknown judge '{judge}'")

def parse_scores(raw: str):
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True, type=Path)
    ap.add_argument("--judge", required=True, choices=["claude", "gemini"])
    ap.add_argument("--model", default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--min-overall", type=float, default=None,
                    help="exit 1 if overall score falls below this (default: never gate)")
    args = ap.parse_args()
    model = args.model or {"claude": "sonnet", "gemini": "gemini-2.5-pro"}[args.judge]

    prompt = f"{RUBRIC}\n\nThe artifacts under review:\n\n{collect(args.app)}"
    try:
        raw = call_judge(args.judge, model, prompt)
    except (RuntimeError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        result = {"judge": args.judge, "model": model, "status": "unavailable", "error": str(e)[:400]}
        print(json.dumps(result, indent=2))
        sys.exit(0)  # judge unavailability never fails a run

    scores = parse_scores(raw)
    result = {"judge": args.judge, "model": model,
              "status": "ok" if scores else "unparsed",
              "scores": scores, "raw": None if scores else raw[-1500:]}
    out = json.dumps(result, indent=2)
    print(out)
    if args.out:
        args.out.write_text(out)
    if args.min_overall is not None and scores and scores.get("overall", 0) < args.min_overall:
        sys.exit(1)

if __name__ == "__main__":
    main()
