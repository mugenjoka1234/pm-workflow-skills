# Common Pitfalls

The canonical copy of the four framing pitfalls to check for when reviewing a metric framing or
experiment readout. If you're editing what one of these means, this is the one place to change it.

## Comparison-group homogeneity

**The claim (hypothetical, not a real number from anywhere in this repo):** "adopters converted
at 28%, non-adopters at 11.5%, so the feature works."
**The check:** is this actually a valid comparison group, or does it fail in one of two ways —
(a) the "non-adopter" bucket secretly mixes two populations (e.g. "actively uses the legacy
version of this exact job" and "never does this job at all"), so the measured gap is partly just
"does this job at all vs. doesn't," nothing to do with the feature; or (b) the comparison is
self-selected rather than assigned — adopters chose to try the new thing, so any gap may just
reflect who was already more engaged, not what the feature did.
**Hypothetical example (self-selection variant, (b) above):** imagine an advanced-filters feature
where adopters show an 18% (9/50) report-request rate vs. 10% (170/1,700) for non-adopters —
directionally positive, but adoption was user-chosen, not randomly assigned, so the two groups
aren't comparable populations to begin with. People who are already heavier reports users are more
likely to discover and try a new filter feature in the first place, independent of any effect the
filter itself has. Note also the tiny adopter denominator: 9/50 can swing several points on a
handful of users.
**How to check:** pull the real split from the warehouse (via whatever query tool is connected)
rather than trusting a doc's own framing of who's in the comparison bucket, and check who is
actually inside each bucket before comparing rates.

## Matched-window deltas

**The claim:** "usage went up 40% after the change, comparing the 90 days before to the 30 days
after."
**The check:** for a self-selected, recently-formed cohort, is the pre/post comparison using
equal-length, calendar-matched windows? A longer "before" window than "after" window mechanically
inflates any reach-type metric (did this account ever do X) purely because it had more calendar
time to accumulate a "yes" in — independent of whether the change did anything.
**How to check:** confirm both windows are the same length and cover comparable calendar periods
(same day-of-week mix, same seasonality) before trusting the delta.

## Real target vs. near-term proxy

**The claim:** treating a proxy metric's result as if it were the real target metric's result,
without saying so.
**The check:** is the doc quietly substituting something measurable-now for the thing that
actually matters, without naming the substitution? The real target metric should still be named
explicitly even when it isn't computable yet — silently swapping in a proxy is a different failure
from correctly saying "the real target isn't measurable yet, so here's a proxy and why it's a
reasonable stand-in."
**How to check:** read the doc's own metric definitions section for whether the target is named
and the proxy substitution (if any) is explicit, not inferred.

## Event precision

**The claim:** a metric built on a coarser event than the precise one actually available — e.g. a
page-path visit standing in for the specific render/impression event that would answer the
question more directly.
**The check:** is there a more precise event already firing that this metric should be using
instead? A page-path visit counts everyone who loaded the page, including people who never saw or
interacted with the specific element the metric claims to measure.
**How to check:** search the warehouse's actual event/column inventory (via whatever query tool
is connected) — not an assumption from the tracking plan's event name alone. Hypothetically: a
metric built on "visited the reports page" can materially overstate a feature's reach versus the
precise `report.impression` event for the element in question, because the page visit counts
everyone who loaded the page, including people who never saw the feature. Checking which events
actually exist, and at what grain, is how that gap gets caught.
