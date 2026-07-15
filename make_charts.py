import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import sqlite3
import pandas as pd
import numpy as np

conn = sqlite3.connect("rca_analysis.db")
CHERRY = "#E23744"
NAVY = "#2F3C7E"
GREEN = "#2E7D32"
GREY = "#4A4A4A"
plt.rcParams["font.family"] = "DejaVu Sans"

# ---------------------------------------------------------
# Chart 1: Status-integrity funnel (marked vs actual)
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 5.5))
labels = ["Marked\nPicked Up", "Actually\nPicked Up", "Marked\nDelivered", "Actually\nReceived"]
values = [6000, 5680, 5935, 5544]
colors = [CHERRY, GREEN, CHERRY, GREEN]
bars = ax.bar(labels, values, color=colors, width=0.55)
for bar, v in zip(bars, values):
    ax.text(bar.get_x()+bar.get_width()/2, v+60, f"{v:,}", ha="center", fontsize=11, fontweight="bold")
ax.set_title("Status Integrity Gap: What's Marked vs. What Actually Happened\n(n=6,000 orders)", fontsize=13, fontweight="bold")
ax.set_ylabel("Orders")
ax.spines[["top","right"]].set_visible(False)
plt.tight_layout()
plt.savefig("chart_1_status_funnel.png", dpi=150)
plt.close()

# ---------------------------------------------------------
# Chart 2: The core bug - marked delivered despite non-receipt
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.5, 5.5))
cats = ["Customer\nreceived order", "Customer did NOT\nreceive order"]
vals = [100.0, 85.7]
colors2 = [GREEN, CHERRY]
bars = ax.bar(cats, vals, color=colors2, width=0.5)
for bar, v in zip(bars, vals):
    ax.text(bar.get_x()+bar.get_width()/2, v+1.5, f"{v}%", ha="center", fontsize=13, fontweight="bold")
ax.set_ylim(0, 110)
ax.set_ylabel("% of orders marked 'Delivered'")
ax.set_title("The Core Bug:\nOrders Get Marked 'Delivered' Even Without Receipt", fontsize=12, fontweight="bold")
ax.spines[["top","right"]].set_visible(False)
plt.tight_layout()
plt.savefig("chart_2_core_bug.png", dpi=150)
plt.close()

# ---------------------------------------------------------
# Chart 3: False pickup rate by address complexity
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.5, 5.5))
cats = ["Standard\naddress", "High-complexity\naddress\n(e.g. prime commercial road)"]
vals = [3.28, 10.69]
colors3 = [GREEN, CHERRY]
bars = ax.bar(cats, vals, color=colors3, width=0.5)
for bar, v in zip(bars, vals):
    ax.text(bar.get_x()+bar.get_width()/2, v+0.2, f"{v}%", ha="center", fontsize=13, fontweight="bold")
ax.set_ylabel("False-pickup rate (%)")
ax.set_title("Address Complexity More Than Triples\nthe False-Pickup Rate", fontsize=12, fontweight="bold")
ax.spines[["top","right"]].set_visible(False)
plt.tight_layout()
plt.savefig("chart_3_address_complexity.png", dpi=150)
plt.close()

# ---------------------------------------------------------
# Chart 4: OTP/photo effectiveness (partial, not full fix)
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.5, 5.5))
cats = ["No OTP/photo\nrequired", "OTP/photo\nrequired"]
vals = [3.01, 1.89]
bars = ax.bar(cats, vals, color=[CHERRY, NAVY], width=0.5)
for bar, v in zip(bars, vals):
    ax.text(bar.get_x()+bar.get_width()/2, v+0.05, f"{v}%", ha="center", fontsize=13, fontweight="bold")
ax.set_ylabel("Non-receipt rate (%) among orders\nwhere food WAS picked up")
ax.set_title("OTP/Photo Helps but Doesn't Solve It:\n~37% Relative Reduction, Not Elimination", fontsize=12, fontweight="bold")
ax.spines[["top","right"]].set_visible(False)
plt.tight_layout()
plt.savefig("chart_4_otp_effectiveness.png", dpi=150)
plt.close()

# ---------------------------------------------------------
# Chart 5: Agent transfers vs resolution time & CSAT
# ---------------------------------------------------------
fig, ax1 = plt.subplots(figsize=(8, 5.5))
transfers = [0, 1, 2, 3]
resolution = [6.8, 10.3, 14.2, 16.8]
csat = [1.59, 1.38, 1.23, 1.07]

ax1.bar([str(t) for t in transfers], resolution, color=CHERRY, width=0.5, label="Avg resolution time (hrs)")
ax1.set_xlabel("Number of agent transfers")
ax1.set_ylabel("Avg refund resolution time (hrs)", color=CHERRY)
ax1.tick_params(axis='y', labelcolor=CHERRY)
ax1.spines[["top"]].set_visible(False)

ax2 = ax1.twinx()
ax2.plot([str(t) for t in transfers], csat, color=NAVY, marker="o", linewidth=2.5, markersize=8, label="Avg CSAT")
ax2.set_ylabel("Avg CSAT (1-5)", color=NAVY)
ax2.tick_params(axis='y', labelcolor=NAVY)
ax2.set_ylim(0, 5)

ax1.set_title("More Support Transfers = Slower Resolution\nand Lower Satisfaction", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.savefig("chart_5_transfers_impact.png", dpi=150)
plt.close()

# ---------------------------------------------------------
# Chart 6: Fishbone (Ishikawa) diagram for the RCA
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(13, 7.5))
ax.set_xlim(0, 13)
ax.set_ylim(0, 7.5)
ax.axis("off")

# Spine
spine_y = 3.75
ax.plot([1.2, 10.8], [spine_y, spine_y], color="black", linewidth=2.5)
# Head (the effect)
head = mpatches.FancyBboxPatch((10.8, spine_y-0.55), 2.0, 1.1, boxstyle="round,pad=0.05",
                                 facecolor=CHERRY, edgecolor="none")
ax.add_patch(head)
ax.text(11.8, spine_y, "Customer receives\nno food, but order\nis marked 'Delivered'",
        ha="center", va="center", fontsize=10.5, color="white", fontweight="bold")

categories = [
    ("People", ["Delivery-partner incentives\nreward speed/volume over\naccuracy of status updates",
                 "No consequence for marking\nstatus incorrectly"], 5.9, "up"),
    ("Process", ["No escalation path when a\npartner can't locate a\nrestaurant \u2014 default is to\nguess or skip, not flag it",
                  "Support routes cases through\nmultiple agents with no\nhanded-off context"], 1.6, "down"),
    ("Technology", ["Pickup/delivery status is\nself-attested, no geofence\nor distance-to-restaurant gate",
                     "OTP/photo proof has a manual\noverride fallback that isn't\nrate-limited or geo-checked"], 5.9, "down"),
    ("Policy / Culture", ["Refunds framed as a\ndiscretionary favor, not a\nservice-recovery obligation",
                            "No SLA tying support\nresponse time to order-status\nintegrity failures"], 1.6, "up"),
]

positions_x = [3.0, 5.4, 7.8, 3.0]
# We'll place two branches above spine and two below, alternating left-right
branch_specs = [
    ("People", 3.0, "up"),
    ("Technology", 6.6, "up"),
    ("Process", 3.0, "down"),
    ("Policy / Culture", 6.6, "down"),
]
content = {
    "People": ["Courier incentives reward speed\nover accuracy of status marks", "No consequence for a wrong\nstatus update"],
    "Technology": ["Status is self-attested \u2014 no\ngeofence / distance-to-restaurant\nvalidation gate", "OTP/photo has a manual\noverride, not rate-limited\nor geo-checked"],
    "Process": ["No escalation path when a partner\ncan't locate a restaurant \u2014\ndefault is guess-and-proceed", "Support routes cases through\nmultiple agents with no\nhanded-off context"],
    "Policy / Culture": ["Refund framed as a discretionary\nfavor, not a service-recovery\nobligation", "No SLA tying response time to\nstatus-integrity failures"],
}

for label, bx, direction in branch_specs:
    if direction == "up":
        tip_y = 6.6
    else:
        tip_y = 0.9
    # diagonal branch line to spine
    ax.plot([bx, bx+1.4], [tip_y, spine_y], color=GREY, linewidth=1.8)
    ax.text(bx-0.1, tip_y + (0.25 if direction=="up" else -0.25), label,
            ha="center", va="bottom" if direction=="up" else "top",
            fontsize=13, fontweight="bold", color=NAVY)
    items = content[label]
    for i, item in enumerate(items):
        frac = 0.35 + i*0.35
        lx = bx + 1.4*frac
        ly = tip_y + (spine_y-tip_y)*frac
        offset = 0.55 if direction == "up" else -0.55
        ax.plot([lx, lx], [ly, ly+offset*0.3], color=GREY, linewidth=1.2, linestyle=(0,(2,2)))
        ax.text(lx, ly+offset*0.35, item, ha="center",
                va="bottom" if direction=="up" else "top",
                fontsize=8.7, color="#222222")

ax.text(6.0, 7.15, "Root Cause Analysis: Why Does a Non-Delivered Order Get Marked 'Delivered'?",
        ha="center", fontsize=15, fontweight="bold", color="#111111")

plt.tight_layout()
plt.savefig("chart_6_fishbone_rca.png", dpi=150)
plt.close()

conn.close()
print("All charts saved.")
