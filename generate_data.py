"""
generate_data.py
Synthetic dataset modeling the specific failure mode described in the RCA:
- Delivery partner marks 'Picked Up' without a validation gate (self-attested)
- Some pickups are false (partner never actually collected the food)
- Delivery partner still proceeds to the customer, then marks 'Delivered'
  even when the customer never received anything
- Existing safeguard (OTP / photo proof) is present for only a subset of
  orders (Zomato varies enforcement by order value/city) and is imperfect —
  it reduces but does not eliminate false-delivered marks (can be bypassed
  when the customer is unreachable, via a manual-override fallback)

This is SYNTHETIC data calibrated to be directionally realistic, not
scraped or real Zomato data.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

np.random.seed(7)

N = 6000
START = datetime(2026, 5, 1)
cities = ["Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Pune", "Kolkata"]

rows = []
for oid in range(1, N + 1):
    city = np.random.choice(cities)
    day_offset = np.random.randint(0, 60)
    order_date = (START + timedelta(days=day_offset)).date().isoformat()

    # Address complexity: prime/complex commercial roads (like the Bellandur
    # Main Road example) are harder for partners to geolocate on first try
    high_complexity_address = np.random.rand() < 0.28

    # Existing safeguard: OTP/photo proof required (varies by order value/city)
    otp_or_photo_required = np.random.rand() < 0.55

    # ---- PICKUP STAGE ----
    # Without a geofence gate, "marked picked up" happens regardless of
    # whether the partner is actually at the restaurant.
    base_bypass_prob = 0.05
    bypass_prob = base_bypass_prob + (0.14 if high_complexity_address else 0)
    pickup_geofence_would_fail = np.random.rand() < bypass_prob  # if we HAD a gate, would it fail?

    # Of those, some fraction genuinely never picked up the food
    if pickup_geofence_would_fail:
        actual_food_picked_up = np.random.rand() < 0.42  # 58% -> real false-pickup case
    else:
        actual_food_picked_up = True

    marked_picked_up = True  # bug: always marked, no gate exists today

    # ---- DELIVERY STAGE ----
    if actual_food_picked_up:
        # normal delivery execution risk (wrong drop, left unattended, etc.)
        base_nonreceipt_prob = 0.035
    else:
        # never picked up -> customer will not receive it
        base_nonreceipt_prob = 1.0

    # OTP/photo requirement reduces (but doesn't eliminate) false-delivered
    # marks for the "actually picked up but delivery execution failed" case
    if actual_food_picked_up and otp_or_photo_required:
        # bypass: partner can still complete OTP by guessing / miscommunication,
        # or upload an unrelated photo, when customer doesn't pick up the call
        otp_bypass_rate = 0.30
        base_nonreceipt_prob = base_nonreceipt_prob * (1 - (1 - otp_bypass_rate) * 0.7)

    customer_received_order = np.random.rand() > base_nonreceipt_prob

    # marked_delivered: the core bug - status is marked regardless of receipt
    # confirmation in the large majority of non-receipt cases
    if customer_received_order:
        marked_delivered = True
    else:
        marked_delivered = np.random.rand() < 0.87  # marked delivered anyway most of the time

    # ---- COMPLAINT / SUPPORT STAGE ----
    if not customer_received_order:
        if not actual_food_picked_up:
            complaint_type = "food_not_picked_up"
        else:
            complaint_type = "marked_delivered_not_received"
        complaint_filed = np.random.rand() < 0.93  # most non-receipt cases get reported
    else:
        complaint_type = "none"
        complaint_filed = False

    if complaint_filed:
        first_response_min = round(np.random.gamma(shape=3, scale=6), 1)
        agent_transfers = np.random.choice([0, 1, 2, 3], p=[0.25, 0.35, 0.25, 0.15])
        # resolution takes longer with more transfers
        refund_resolution_hours = round(np.random.gamma(shape=2 + agent_transfers, scale=3.5), 1)
        csat_score = int(np.clip(np.random.normal(2.0 - 0.3 * agent_transfers, 0.7), 1, 5))
    else:
        first_response_min = np.nan
        agent_transfers = 0
        refund_resolution_hours = np.nan
        csat_score = int(np.clip(np.random.normal(4.3, 0.6), 1, 5))

    # Repeat order penalty for the affected group
    if complaint_filed:
        repeat_prob = max(0.30 - 0.03 * agent_transfers, 0.05)
    else:
        repeat_prob = 0.55
    repeat_order_30d = np.random.rand() < repeat_prob

    rows.append({
        "order_id": oid,
        "city": city,
        "order_date": order_date,
        "high_complexity_address": high_complexity_address,
        "otp_or_photo_required": otp_or_photo_required,
        "pickup_geofence_would_fail": pickup_geofence_would_fail,
        "actual_food_picked_up": actual_food_picked_up,
        "marked_picked_up": marked_picked_up,
        "customer_received_order": customer_received_order,
        "marked_delivered": marked_delivered,
        "complaint_type": complaint_type,
        "complaint_filed": complaint_filed,
        "first_response_min": first_response_min,
        "agent_transfers": agent_transfers,
        "refund_resolution_hours": refund_resolution_hours,
        "csat_score": csat_score,
        "repeat_order_30d": repeat_order_30d,
    })

df = pd.DataFrame(rows)
df.to_csv("orders_rca.csv", index=False)
print(df.shape)
print(df.complaint_type.value_counts(normalize=True).round(3))
print("\nMarked delivered despite non-receipt:",
      round(100 * df[(~df.customer_received_order)].marked_delivered.mean(), 1), "%")
