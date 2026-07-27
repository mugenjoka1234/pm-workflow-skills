#!/usr/bin/env python3
"""Generate canned CSV fixture data for the ship-to-signal brewlog example.

Stdlib only, deterministic (random.seed(42), fixed date range, no wall-clock
reads). Writes four CSVs next to this script; each row's metric is built from
a per-window base rate plus +/-10% relative day noise, with a 0.8 weekend
multiplier applied to visitors/brews_logged (per the brief). The resulting
numbers are *designed* to land on specific verdicts once later ship-to-signal
skills read them back out -- see canned-data/README.md for the mapping from
CSV to data-request to verdict.

v0.2.0 ships 2026-07-01. Baseline window: 2026-06-01 - 2026-06-30. Post
window: 2026-07-02 - 2026-07-26 (2026-07-01 itself is the ship/deploy day --
data for it is generated, but it is deliberately excluded from every
baseline/post window elsewhere in the docs and in this file's own checks,
since the five fixture commits land at different times *during* that day).
"""
import csv
import datetime
import os
import random

random.seed(42)

HERE = os.path.dirname(os.path.abspath(__file__))

DATE_START = datetime.date(2026, 6, 1)
DATE_END = datetime.date(2026, 7, 26)
SHIP_DATE = datetime.date(2026, 7, 1)
POST_START = datetime.date(2026, 7, 2)

# Cohorts need 7 full days to mature (cohort_date + 7 <= DATE_END); the last
# cohort_date with a valid d7 read is therefore 2026-07-19.
LAST_MATURE_COHORT = DATE_END - datetime.timedelta(days=7)

WEEKEND_MULTIPLIER = 0.8


def daterange(start, end):
    d = start
    while d <= end:
        yield d
        d += datetime.timedelta(days=1)


def mondays(start, end):
    """Monday-start week_start values whose full 7-day week is within [start, end]."""
    d = start
    while d.weekday() != 0:  # advance to the first Monday
        d += datetime.timedelta(days=1)
    while d + datetime.timedelta(days=6) <= end:
        yield d
        d += datetime.timedelta(days=7)


def is_weekend(d):
    return d.weekday() >= 5  # Saturday=5, Sunday=6


def jitter(mean, lo=-0.10, hi=0.10):
    """Apply +/-10% relative day noise to a mean value."""
    return mean * (1 + random.uniform(lo, hi))


def write_csv(filename, header, rows):
    path = os.path.join(HERE, filename)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"{filename}: {len(rows)} rows")


# --- daily_signup_funnel.csv -------------------------------------------------
# Designed verdict: MOVED up. June conversion ~3.2%, post (Jul 2-26) ~3.8%.
BASE_VISITORS = 1200
JUNE_SIGNUP_RATE = 0.032
POST_SIGNUP_RATE = 0.038


def gen_signup_funnel():
    rows = []
    signups_by_date = {}
    for d in daterange(DATE_START, DATE_END):
        weekend_mult = WEEKEND_MULTIPLIER if is_weekend(d) else 1.0
        visitors = round(jitter(BASE_VISITORS * weekend_mult))
        # July 1 is the ship day: the one-step-signup fix (chg-2) lands
        # partway through it. Treated as live post-launch for generation
        # purposes, but excluded from both windows in every downstream doc.
        rate = JUNE_SIGNUP_RATE if d < SHIP_DATE else POST_SIGNUP_RATE
        signups = round(visitors * jitter(rate))
        signups_by_date[d] = signups
        rows.append((d.isoformat(), visitors, signups))
    write_csv("daily_signup_funnel.csv", ["date", "visitors", "signups"], rows)
    return signups_by_date


# --- daily_brew_logs.csv -----------------------------------------------------
# Designed verdict: MOVED down. June duplicate share ~4%, post ~0.2%.
BASE_BREWS = 550
JUNE_DUPLICATE_RATE = 0.04
POST_DUPLICATE_RATE = 0.002


def gen_brew_logs():
    rows = []
    for d in daterange(DATE_START, DATE_END):
        weekend_mult = WEEKEND_MULTIPLIER if is_weekend(d) else 1.0
        brews = round(jitter(BASE_BREWS * weekend_mult))
        # July 1 is the ship day: the dedupe fix (chg-3) lands partway
        # through it. Treated as live post-launch for generation purposes,
        # but excluded from both windows in every downstream doc.
        rate = JUNE_DUPLICATE_RATE if d < SHIP_DATE else POST_DUPLICATE_RATE
        duplicates = round(brews * max(0.0, jitter(rate)))
        rows.append((d.isoformat(), brews, duplicates))
    write_csv("daily_brew_logs.csv", ["date", "brews_logged", "duplicates"], rows)


# --- weekly_tasting_adoption.csv ---------------------------------------------
# Designed verdict: level read, no baseline (feature is brand new).
# Post-launch weeks land at 14-18% of WAU.
BASE_WAU = 3000
RAMP_ADOPTION_RATE = 0.08  # week containing the ship day: feature live <7 days
POST_ADOPTION_RATE = 0.16


def gen_weekly_tasting_adoption():
    rows = []
    for week_start in mondays(DATE_START, DATE_END):
        week_end = week_start + datetime.timedelta(days=6)
        wau = round(jitter(BASE_WAU))
        if week_end < SHIP_DATE:
            # Fully before the feature shipped: tasting_note_added didn't exist yet.
            tasting_note_users = 0
        elif week_start <= SHIP_DATE <= week_end:
            # Ship day falls inside this week: feature live for a partial week only.
            tasting_note_users = round(wau * jitter(RAMP_ADOPTION_RATE))
        else:
            tasting_note_users = round(wau * jitter(POST_ADOPTION_RATE))
        rows.append((week_start.isoformat(), wau, tasting_note_users))
    write_csv("weekly_tasting_adoption.csv", ["week_start", "wau", "tasting_note_users"], rows)


# --- d7_retention_cohorts.csv -------------------------------------------------
# Designed verdict: INCONCLUSIVE for tasting-vs-all in July. Both subgroups
# share the same true ~22% d7 retention rate (no injected effect); the
# tasting subgroup is a small fraction of each cohort, so day-to-day noise
# and integer rounding on a small n produce wide, overlapping swings against
# the all-users rate rather than a clean separation.
TASTING_SHARE_OF_NEW_USERS = 0.30
D7_RETENTION_RATE = 0.22


def gen_d7_retention_cohorts(signups_by_date):
    rows = []
    for d in daterange(DATE_START, LAST_MATURE_COHORT):
        new_users = signups_by_date[d]
        if d < SHIP_DATE:
            # Tasting notes didn't exist yet: no tasting subgroup in this cohort.
            tasting_users = 0
            d7_retained_tasting = 0
        else:
            tasting_users = round(new_users * jitter(TASTING_SHARE_OF_NEW_USERS))
            d7_retained_tasting = round(tasting_users * jitter(D7_RETENTION_RATE))
        d7_retained_all = round(new_users * jitter(D7_RETENTION_RATE))
        rows.append((d.isoformat(), new_users, tasting_users, d7_retained_all, d7_retained_tasting))
    write_csv(
        "d7_retention_cohorts.csv",
        ["cohort_date", "new_users", "tasting_users", "d7_retained_all", "d7_retained_tasting"],
        rows,
    )


def main():
    signups_by_date = gen_signup_funnel()
    gen_brew_logs()
    gen_weekly_tasting_adoption()
    gen_d7_retention_cohorts(signups_by_date)


if __name__ == "__main__":
    main()
