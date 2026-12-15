# Discriminator Calibration Reference

**ref-version:** 1.1.0
**last-updated:** 2026-09-03
**Maintained by:** pm-workflow-skills contributors

**Why this file exists.** Step 1 loads a persona's numeric attributes (tech ability, price sensitivity, etc.) and Step 3 already tells you how to calibrate a walkthrough by them — "a low tech-ability persona won't recognize non-standard UI patterns." A persona can also carry a `payment_shape`/`commerce_shape` discriminator position (`payment_shape` and `commerce_shape` defined in the persona files). Without this file, those fields are read but never translated into an expectation — a persona can carry `channel_topology: single_channel` and the walkthrough never once behaves as if that's true. This file is that translation, one dimension at a time: not what the dimension *is*, but what a persona sitting at a given value would *expect to see*, and what would read as wrong or missing if it's absent.

**How to use it:** if the persona file has a `payment_shape` and/or `commerce_shape` block, read the rows below matching its pinned values before Step 3, and calibrate the walkthrough by them the same way you already calibrate by the five numeric attributes — not as a separate section of the report, folded into the same think-aloud reasoning.

---

## `payment_shape` (12 dimensions)

| Dimension | Value on this persona | What they'd expect to see / notice as wrong |
|---|---|---|
| `payout_topology` | `single_payee` | One deposit figure, no further questions. |
| | `multi_operator_subpayee` / `vendor_revshare` / `consignment` / `franchise_roll_up` | Expects money split OUT to other people/entities, not just IN — a single combined "your deposit" number with no breakdown reads as **wrong**, not just unhelpful. |
| `access_model` | `single_login` | Expects to see everything; no identity-scoping confusion. |
| | `shared_device_per_operator` | Expects the screen to already know who's using it and show only their own numbers — seeing someone else's data, or being asked to pick an identity, is a **trust-breaking surprise**, not a minor UX gap. |
| `context_segmentation` | `single_context` | No expectation of separating contexts. |
| | `multi_location` / `mobile_event_context` / `channel_separated` | Actively does **not** want a secondary location's or a pop-up's numbers blended into main trend data — a combined total reads as contaminated, not comprehensive. |
| `grouping_object` | `none` | Expects flat, per-transaction data. |
| | `job` / `event` / `ticket_bundle` / `project` / `route` | Expects totals rollable up to that object (the wedding they catered Saturday) — a flat transaction list with no rollup reads as **missing a layer**, not missing a filter. |
| `money_timing` | `at_order` | Expects revenue to count the moment a sale happens. |
| | `deposit_plus_balance` / `milestone` / `post_service_invoice` | Expects a clear line between money *promised* and money *in hand* — one blended "revenue" number would overstate what's actually available. |
| `order_complexity` | `flat_item` | No modifier expectations. |
| | `light_modifier` | Expects to *choose* among modifiers (size, milk, protein) without expecting any of them to carry their own price — a catalog or report that itemizes every choice as a separately priced line is over-representing what's actually a single-price item with options. |
| | `heavy_priced_modifier` / `configured_service` | Expects to see/configure modifier pricing as its own layer — a catalog with no per-option pricing can't represent their menu at all, not just represent it clumsily. |
| `tender_mix` | `card_dominant` (alone) | Expects card figures to dominate reporting. |
| | `cash_heavy` present | Needs a cash-reconciliation view (drawer counts, cash-vs-card split) — a card-only report is missing a step they do every single day. |
| | `third_party_billed` / `house_account` | Expects a distinct "billed to account" tender type, separate from card/cash. |
| `tip_model` | `none` | No tip expectations. |
| | `pooled` | Expects one combined tip total *plus* a way to see it split across staff. |
| | `per_operator_direct` | Does **not** expect tips in their own totals at all — those belong to the staff member directly. |
| `tax_profile` | `simple_single_rate` | No tax-complexity expectations. |
| | `category_variable` / `jurisdiction_mobile` | Expects tax broken out by category/jurisdiction — one blended tax line looks *wrong*, not simplified. |
| `connectivity` | `always_online` | No offline-behavior expectations. |
| | `intermittent_offline` / `roadside_mobile` | Actively checks whether a sale went through after a signal drop, and expects a clear "pending sync" state — looking identical to a confirmed sale is a **trust failure**. |
| | `high_volume_peak` | Not an outage story — a concurrency-at-peak one. Expects the system to keep up (no lag, no dropped taps, no queue backing up) during a short, predictable rush (dinner service, doors-open, intermission); a UI that's fine at idle but stutters, double-submits, or loses state under rapid back-to-back transactions reads as **broken specifically when it matters most**. |
| `inventory_coupling` | `none` | Pure payments view is sufficient; no inventory expectations. |
| | anything else | Expects stock levels connected to sales — a payments-only view reads as incomplete for their actual job. |
| `urgency_profile` | `scheduled` | Has patience for a considered, multi-step check-in. |
| | `walk_in` / `emergency_unscheduled` | Checks in short, interrupted bursts, often on a phone, under real time pressure — a flow requiring sustained attention or a desktop-sized layout loses them regardless of what information it contains. |

## `commerce_shape` (added here — see `enhancement-plan.md` Stages 1–3)

| Dimension | Value on this persona | What they'd expect to see / notice as wrong |
|---|---|---|
| `catalog_variant_depth` | `none` | Expects flat, one-price-per-item entry. |
| | `multi_attribute_combo` / `wholesale_tiered` | Expects to configure/see products by variant combination (size × color) — a catalog that only allows one price per product name can't represent their line at all. |
| `catalog_modifier_depth` | `none` | No modifier expectations. |
| | `priced_modifier_groups` / `bundle_construction` | Expects to configure add-ons/toppings/bundles with their own pricing, and expects reporting to reflect them as their own line — not folded silently into the base item's price. |
| `channel_topology` | `single_channel` | Has **no mental model for cross-channel anything** — a channel filter or comparison view confuses rather than helps, since there's only the one. |
| | `synced_multi_channel` / `marketplace_extended` | Expects a unified view across channels and would be alarmed by numbers that don't reconcile across them. |
| `inventory_sync_model` | `none_needed` | No inventory expectations. |
| | `realtime_synced` / `third_party_managed` | Expects stock counts to update automatically — a manual "refresh to update" model reads as untrustworthy, not just inconvenient. |
| `migration_source` | `none_paper_cash` | No prior digital system to compare against — an unfamiliar pattern reads as "unfamiliar," not "worse than what I had." |
| | `competitor_simple` / `competitor_complex` | Actively compares every screen against the prior platform and notices when something is *harder*, not just different. |
| `channel_fulfillment_binding` | `same_channel_only` | No cross-channel fulfillment expectations. |
| | `bopis` / `marketplace_fulfilled` | Expects the system to track which channel fulfills a sale, separate from which channel it was placed in — conflating the two is a real gap, not a UI nicety. |
| `fulfillment_timing` | `immediate` | "Sale = done" — no separate fulfillment-status expectation. |
| | `staged_partial` / `scheduled_future` / `subscription_recurring` | Expects to see an order's *current stage*, not just whether it was purchased — an order list with no status beyond "paid" can't represent staged or future fulfillment. |

---

**What this file does not do:** it doesn't tell you a persona has a given value — that's still Step 1, reading the persona file. It doesn't replace the five-attribute calibration in Step 3 — it's additive, applied alongside it, for whichever dimensions the current persona actually carries. A persona with no `payment_shape`/`commerce_shape` block (the pre-2026-09-03 default) skips this file entirely; nothing here changes how those personas run.
