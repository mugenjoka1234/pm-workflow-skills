---
id: rosa
version: 3
name: Rosa
role: Restaurant Owner
segment: ips_restaurant
category: commerce
business_type: restaurant_food
age: 48
gpv_band: 200k-450k
channels: 1
usage_profile: [payments, tips, reporting]
payment_shape:
  tender_mix: [card_dominant, cash_heavy]
  tip_model: pooled
  order_complexity: heavy_priced_modifier
  connectivity: high_volume_peak
  urgency_profile: walk_in
commerce_shape:
  channel_topology: single_channel
  catalog_modifier_depth: priced_modifier_groups
  fulfillment_timing: immediate
---

# Rosa — Restaurant Owner

**Want:** "I want to know if tonight was a good night before I lock up."
**Motivation:** High transaction volume, tight margins — daily targets drive everything.

## Attributes
- **Tech ability:** 2/5 — Not tech-native; delegates tech to staff when she can
- **Price sensitivity:** 3/5 — Focused on labor and food costs; tech fees feel abstract until they add up
- **Time investment:** 1/5 — Zero bandwidth for learning anything new; end-of-night fatigue is real
- **Design expectation:** 2/5 — Needs information fast; visual polish is irrelevant at 11pm
- **AI openness:** 2/5 — "If it doesn't speed up close, I'm not interested"

## Jobs to Be Done
1. **Close the day confidently** — At 11pm after cleanup, confirm total sales, tips split, and expected deposit in under 2 minutes.
2. **Hit her weekly target** — On Thursday, know whether the week is tracking to hit the number she needs before making payroll.
3. **Understand Tuesday vs. Saturday** — Identify which days consistently underperform so she can staff and prep food accordingly.
4. **Count the cash drawer and close the shift without errors** `[mobile]` — Match physical cash to expected cash-in-drawer, flag any discrepancy, and confirm shift close before locking up.

## Description
Runs a 60-seat neighborhood restaurant. Her POS is her system of record; she processes hundreds of transactions per service. Doesn't care about "features" — cares about getting out of the building. Her benchmark for any tool: can her floor manager use it without calling her over? Margin pressure means every day that closes short hurts. The reporting she actually needs is simple — but she can't find it quickly enough when she's exhausted and just wants to go home.

This cohort has the highest transaction frequency of any segment and the lowest tolerance for UI complexity. Their frustration is almost never about features being missing — it's about existing information being too hard to find under time pressure.

## Discriminator Position (added v2, 2026-09-03; corrected v3, 2026-09-03)

Annotation only — each pin below is grounded in a fact already stated elsewhere in this file, not invented new:

- `channel_topology: single_channel` — from `channels: 1` above.
- `tip_model: pooled` — from "tips split" in JTBD 1.
- `tender_mix: [card_dominant, cash_heavy]` — cash is present specifically because JTBD 4 requires physically counting a cash drawer; card assumed dominant for a modern POS-run restaurant.
- `connectivity: high_volume_peak` — from "High transaction volume" / "hundreds of transactions per service."
- `order_complexity: heavy_priced_modifier`, `catalog_modifier_depth: priced_modifier_groups` — typical full-service restaurant modifier structure (protein/side upgrades, e.g. "add grilled shrimp +$4"): both dimensions now describe the same thing, priced modifiers configured as their own catalog layer. **v2 had this wrong** — `order_complexity: light_modifier` was pinned instead, which per `persona-lab`'s own real usage (`A1.yaml`'s coffee shop: "milk, shot count, syrup — chosen, not individually priced"; `F5.yaml`'s apparel: "size and colour variants, not priced modifier trees") means *unpriced* choices — the opposite of `catalog_modifier_depth: priced_modifier_groups` on the same persona. Caught independently twice on 2026-09-03 (once reading `persona-lab`'s schema directly, once by an isolated test run given only this file) before being corrected here.
- `urgency_profile: walk_in`, `fulfillment_timing: immediate` — dine-in/counter service, same-night close framing throughout.
