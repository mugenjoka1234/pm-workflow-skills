#!/usr/bin/env python3
"""Two-proportion power calculation for experiment design."""

import argparse
import json
import math
import sys
from statistics import NormalDist


def main():
    parser = argparse.ArgumentParser(description="Two-proportion power calculation")
    parser.add_argument("--baseline-rate", type=float, required=True, help="Baseline conversion rate p1")
    parser.add_argument("--mde-rel", type=float, required=True, help="Relative minimum detectable effect, e.g. 0.10 for 10 percent lift")
    parser.add_argument("--daily-eligible", type=int, required=True, help="Daily eligible sample size")
    parser.add_argument("--alpha", type=float, default=0.05, help="Significance level")
    parser.add_argument("--power", type=float, default=0.8, help="Statistical power")
    parser.add_argument("--variants", type=int, default=2, help="Number of variants")

    args = parser.parse_args()

    p1 = args.baseline_rate
    mde_rel = args.mde_rel
    daily_eligible = args.daily_eligible
    alpha = args.alpha
    power = args.power
    variants = args.variants

    # Input validation
    if p1 <= 0 or p1 >= 1:
        print(f"Error: baseline-rate must be in (0, 1), got {p1}", file=sys.stderr)
        sys.exit(2)

    if mde_rel <= 0:
        print(f"Error: mde-rel must be > 0, got {mde_rel}", file=sys.stderr)
        sys.exit(2)

    if daily_eligible <= 0:
        print(f"Error: daily-eligible must be > 0, got {daily_eligible}", file=sys.stderr)
        sys.exit(2)

    p2 = p1 * (1 + mde_rel)

    if p2 >= 1:
        print(f"Error: calculated p2 ({p2}) must be < 1 (reduce mde-rel or baseline-rate)", file=sys.stderr)
        sys.exit(2)

    # Calculate critical values
    z_a = NormalDist().inv_cdf(1 - alpha / 2)
    z_b = NormalDist().inv_cdf(power)

    # Calculate sample size per arm
    numerator = (z_a + z_b) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2))
    denominator = (p2 - p1) ** 2
    n_per_arm = math.ceil(numerator / denominator)

    # Calculate total and duration
    n_total = n_per_arm * variants
    est_duration_days = math.ceil(n_total / daily_eligible)

    # Output JSON
    output = {
        "inputs": {
            "baseline_rate": p1,
            "mde_rel": mde_rel,
            "daily_eligible": daily_eligible,
            "alpha": alpha,
            "power": power,
            "variants": variants,
        },
        "p1": p1,
        "p2": p2,
        "n_per_arm": n_per_arm,
        "n_total": n_total,
        "est_duration_days": est_duration_days,
    }

    print(json.dumps(output))


if __name__ == "__main__":
    main()
