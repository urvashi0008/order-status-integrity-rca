# Why Does an Order That Was Never Delivered Get Marked "Delivered"?
### Root Cause Analysis, Funnel Breakdown & Fix Proposal — Zomato Order Status Integrity

**Author:** [Your Name] · **Role target:** Product Analyst
**Tools used:** SQL (SQLite), Python (pandas, matplotlib), Excel (formulas + native charts), Power BI (DAX)
**Trigger:** a real personal incident — a delivery partner who couldn't locate
the restaurant marked the order "Picked Up" anyway, then "Delivered" after
calling to say he never collected it, leaving the customer to chase support
for a refund.

---

## 1. The Incident, Reframed as a Product Question

The individual complaint was about one bad delivery. The product question
underneath it is different and more useful: **what stops a delivery status
from being marked incorrectly, and how often does it happen?** If a partner
can mark "Picked Up" without being at the restaurant, and "Delivered"
without the customer receiving anything, that's not a one-off — it's a
missing validation gate in the order-status state machine.

This case study treats it that way: root-cause it, quantify it, and design
a fix + test plan a PA would actually ship.

> **Data note:** built on a synthetic dataset (n=6,000 orders) calibrated
> to be directionally realistic, not real Zomato data — the method is the
> deliverable.

## 2. Root Cause Analysis

**Five Whys**

1. **Why** did the customer not receive their food? The delivery partner
   marked the order "Delivered" without ever dropping it off.
2. **Why** could he mark it delivered without delivering? Status updates
   are self-attested by the partner — there's no independent check.
3. **Why** is there no independent check? The existing safeguard (OTP /
   photo proof) is controlled entirely by the partner's device and has a
   manual-override fallback for when the customer is unreachable.
4. **Why** does that override exist without limits? It was built for a
   legitimate edge case (customer genuinely unreachable) but shipped
   without rate-limiting or geo-verification, so it's usable as a general
   bypass.
5. **Why** wasn't a harder gate (e.g. GPS geofence) built in the first
   place? The status flow was designed for the happy path — a partner
   acting in good faith — not for the adversarial or error case (partner
   can't find the restaurant, doesn't want to lose time, marks it anyway).

**Fishbone (Ishikawa) view**

![Fishbone RCA](images/chart_6_fishbone_rca.png)

**Root cause statement:** Pickup and delivery status are self-attested by
the delivery partner with no independent geofence/distance validation
gate. The existing OTP/photo safeguard reduces but does not eliminate
false status marks, and there is no escalation path for a partner who
genuinely can't locate a restaurant — so the fastest option for the
partner is to mark it "picked up" and keep moving.

## 3. Status-Integrity Funnel

```sql
SELECT COUNT(*) AS orders_placed, SUM(marked_picked_up) AS marked_picked_up,
       SUM(actual_food_picked_up) AS actually_picked_up,
       SUM(marked_delivered) AS marked_delivered,
       SUM(customer_received_order) AS actually_received
FROM orders;
```

![Status funnel](images/chart_1_status_funnel.png)

Of 6,000 orders: **94.7%** of "picked up" marks were true, and **93.4%**
of "delivered" marks were true. That sounds high until you isolate what
happens specifically when something goes wrong:

```sql
SELECT customer_received_order, SUM(marked_delivered) AS marked_delivered_count,
       ROUND(100.0*SUM(marked_delivered)/COUNT(*),1) AS pct_marked_delivered
FROM orders GROUP BY customer_received_order;
```

![The core bug](images/chart_2_core_bug.png)

**This is the finding that matters:** among orders the customer never
received, **85.7% were still marked "Delivered."** The app's status field
isn't a reliable signal of what actually happened — which is exactly what
turns a single bad delivery into a support-chasing ordeal, because the
system itself doesn't flag the order as a problem.

## 4. Where False Pickups Concentrate

```sql
SELECT high_complexity_address, ROUND(100.0*SUM(CASE WHEN NOT actual_food_picked_up
       THEN 1 ELSE 0 END)/COUNT(*),2) AS false_pickup_rate_pct
FROM orders GROUP BY high_complexity_address;
```

![Address complexity](images/chart_3_address_complexity.png)

False-pickup rate more than **triples** for high-complexity addresses
(10.7% vs 3.3%) — commercial strips, prime roads with non-sequential
numbering, buildings with multiple entrances. This matches the original
incident exactly: a restaurant on a "prime main road" that should have
been easy to find. The RCA's "Process" branch (no escalation path) is the
direct product of this: when address-finding fails, the partner has no
good option except guess-and-proceed.

## 5. Does the Existing Safeguard (OTP/Photo) Actually Work?

```sql
SELECT otp_or_photo_required, ROUND(100.0*SUM(CASE WHEN NOT customer_received_order
       THEN 1 ELSE 0 END)/COUNT(*),2) AS non_receipt_rate_pct
FROM orders WHERE actual_food_picked_up = 1
GROUP BY otp_or_photo_required;
```

![OTP effectiveness](images/chart_4_otp_effectiveness.png)

OTP/photo requirement cuts the non-receipt rate from 3.01% to 1.89% — a
real, meaningful **37% relative reduction**. This is the nuance worth
naming explicitly: **the safeguard isn't useless, it's incomplete.** It
helps against casual errors but doesn't stop a determined bypass (guessed
OTP when the call goes unanswered, an unrelated photo). That's exactly
the "can be bypassed" problem flagged in the original complaint — the
data confirms it rather than just asserting it.

## 6. What This Costs in Support Load and Retention

```sql
SELECT agent_transfers, ROUND(AVG(refund_resolution_hours),1) AS avg_resolution_hours,
       ROUND(AVG(csat_score),2) AS avg_csat
FROM orders WHERE complaint_filed = 1 GROUP BY agent_transfers;
```

![Transfers impact](images/chart_5_transfers_impact.png)

Every additional agent transfer adds roughly **3-4 hours** to refund
resolution time and measurably drags CSAT down (1.59 → 1.07 across 0 to 3
transfers) — this is the "explained the situation to 3 different people"
pattern from the original complaint, quantified. And the retention cost:
30-day repeat rate is **55.1%** for unaffected customers vs **29-34%** for
customers with a false-pickup or false-delivery complaint — roughly a
20-25 point gap, on top of the immediate refund cost.

## 7. Recommended Fix

**Two changes, ranked by leverage:**

1. **Geofence-gated status transitions.** "Picked Up" can only be marked
   when the partner's device is within a defined radius (e.g. 100-150m) of
   the restaurant's registered location; "Delivered" requires proximity to
   the customer's address. This directly closes the self-attestation gap
   identified in the RCA's Technology branch — it doesn't rely on the
   partner's honesty or the customer's responsiveness.
2. **A real escalation path for "can't locate restaurant."** Instead of
   the only options being "find it eventually" or "mark it anyway," add an
   in-app "I can't locate this restaurant" action that pings restaurant +
   support immediately, before any status is touched. This addresses the
   Process branch directly, and is cheap to build relative to its impact
   since the failure mode is already common enough to have its own
   pattern (10.7% on complex addresses).

*(OTP/photo stays as a secondary layer — geofencing addresses the "can be
bypassed" gap the original complaint specifically raised, without removing
a mechanism that's already delivering a real 37% improvement.)*

## 8. A/B Test Design

**Hypothesis:** Geofence-gating the "Picked Up" status transition will
reduce the false-pickup rate without materially increasing courier
active-time per order (the plausible cost — partners may need extra time
navigating to the exact geofenced point).

**Unit of randomization:** Delivery partner ID (not order), since the
behavior being changed is a partner-level action; randomizing by order
would let the same partner experience both flows inconsistently.

**Arms:**
- **Control** — current flow, status is self-attested
- **Treatment** — "Picked Up" requires geofence proximity to the
  restaurant; "I can't locate this restaurant" escalation action added

**Eligibility:** All orders, but pre-registered subgroup analysis on
high-complexity addresses (expected to show the largest effect).

**Primary metric:** False-pickup rate (marked picked up but food not
actually collected — proxied operationally by "restaurant confirms no
handoff" or downstream non-receipt complaints tied to pickup, since geofencing
itself would make the false state nearly unobservable once live).
- Baseline: 5.33%
- MDE: -3.3 points (to 2.0%)
- **Sample size:** ~499 orders per arm (α=0.05, power=0.80,
  two-proportion z-test) — a smaller, more conservative MDE (5.33% →
  3.5%) would need ~1,977 orders per arm; use whichever matches actual
  order volume in the test market

**Guardrail metrics:**
- **Courier active time per order** — must not increase materially (a
  geofence radius that's too tight could strand partners near
  hard-to-enter buildings)
- **Order cancellation rate** — watch for partners abandoning orders they
  can't geofence into, rather than escalating properly
- **Delivered-mark accuracy** — should hold or improve, not regress

**Secondary metric:** "Marked Delivered despite non-receipt" rate — should
fall as the linked pickup integrity improves and the escalation path
absorbs cases that used to become false marks.

**Read-out plan:** Run in 1-2 high-complexity-address-heavy cities first
(where effect size is largest and fastest to detect), 3-4 week window;
ship broadly if primary metric hits MDE with no guardrail regression.

## 9. Excel & Power BI Deliverables

This project includes a live Excel dashboard (`rca_dashboard.xlsx`) with
formulas (not hardcoded values) driving four pivot views — Status Funnel,
Complaint & OTP analysis, Support Ops, and a summary Dashboard tab with
native charts — so the whole analysis recalculates if the underlying data
changes. It also includes a Power BI DAX measures file
(`powerbi_dax_measures.dax`) with the same metrics written as DAX, ready
to paste into Power BI Desktop against the same dataset, plus suggested
visuals (KPI cards, funnel visual, segmented column charts, time
intelligence measures for month-over-month tracking).

## 10. What I'd Want Real Data For

This is a synthetic model calibrated to be directionally realistic, not a
claim about Zomato's actual false-pickup or false-delivery rates. With
real data, next steps: validate the geofence-radius assumption against
actual GPS accuracy in dense urban cores, check whether false-pickup
correlates with partner tenure/rating (a People-branch hypothesis this
model doesn't test), and run the proposed A/B test for real before
concluding the fix works as designed.

---

**Files in this project:** `generate_data.py` (synthetic data), `analysis.sql`
(SQL layer), `make_charts.py` (charts + fishbone diagram),
`rca_dashboard.xlsx` (Excel pivot + dashboard), `powerbi_dax_measures.dax`
(Power BI DAX), `case_study.md` (this write-up).
