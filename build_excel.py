import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, Reference
from openpyxl.utils import get_column_letter

df = pd.read_csv("orders_rca.csv")
bool_cols = ["high_complexity_address", "otp_or_photo_required", "pickup_geofence_would_fail",
             "actual_food_picked_up", "marked_picked_up", "customer_received_order",
             "marked_delivered", "complaint_filed", "repeat_order_30d"]
for c in bool_cols:
    df[c] = df[c].map({True: 1, False: 0, "True": 1, "False": 0})

wb = Workbook()

FONT = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="990011")
HEADER_FONT = Font(name=FONT, bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(name=FONT, bold=True, size=16, color="990011")
SUBTITLE_FONT = Font(name=FONT, size=10, italic=True, color="6B6B6B")
LABEL_FONT = Font(name=FONT, bold=True, size=11)
BIG_STAT_FONT = Font(name=FONT, bold=True, size=28, color="990011")
STAT_CAPTION_FONT = Font(name=FONT, size=10, color="4A4A4A")
thin = Side(style="thin", color="D9D9D9")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

# =====================================================================
# Sheet: Raw Data
# =====================================================================
ws_raw = wb.active
ws_raw.title = "Raw Data"
cols = list(df.columns)
for j, col in enumerate(cols, start=1):
    c = ws_raw.cell(row=1, column=j, value=col)
    c.font = HEADER_FONT
    c.fill = HEADER_FILL
for i, row in enumerate(df.itertuples(index=False), start=2):
    for j, val in enumerate(row, start=1):
        v = val
        if isinstance(v, float) and np.isnan(v):
            v = None
        ws_raw.cell(row=i, column=j, value=v)
for j, col in enumerate(cols, start=1):
    ws_raw.column_dimensions[get_column_letter(j)].width = max(12, len(col) + 2)
ws_raw.freeze_panes = "A2"
N = len(df)
LAST_ROW = N + 1

def col_letter(name):
    return get_column_letter(cols.index(name) + 1)

# =====================================================================
# Sheet: Pivot - Status Funnel
# =====================================================================
ws1 = wb.create_sheet("Pivot - Status Funnel")
ws1["A1"] = "Status Integrity Funnel"
ws1["A1"].font = TITLE_FONT
ws1["A2"] = "All figures computed live via formulas against Raw Data"
ws1["A2"].font = SUBTITLE_FONT

headers = ["Stage", "Count", "% of Orders Placed"]
for j, h in enumerate(headers, start=1):
    c = ws1.cell(row=4, column=j, value=h)
    c.font = HEADER_FONT
    c.fill = HEADER_FILL

rd = "'Raw Data'!"
mp = col_letter("marked_picked_up")
afp = col_letter("actual_food_picked_up")
md = col_letter("marked_delivered")
cro = col_letter("customer_received_order")

stages = [
    ("Orders Placed", f"=COUNTA({rd}A2:A{LAST_ROW})"),
    ("Marked Picked Up", f"=SUM({rd}{mp}2:{mp}{LAST_ROW})"),
    ("Actually Picked Up", f"=SUM({rd}{afp}2:{afp}{LAST_ROW})"),
    ("Marked Delivered", f"=SUM({rd}{md}2:{md}{LAST_ROW})"),
    ("Actually Received", f"=SUM({rd}{cro}2:{cro}{LAST_ROW})"),
]
for i, (label, formula) in enumerate(stages, start=5):
    ws1.cell(row=i, column=1, value=label).border = BORDER
    ws1.cell(row=i, column=2, value=formula).border = BORDER
    ws1.cell(row=i, column=3, value=f"=B{i}/$B$5").border = BORDER
    ws1.cell(row=i, column=3).number_format = "0.0%"

ws1.column_dimensions["A"].width = 24
ws1.column_dimensions["B"].width = 14
ws1.column_dimensions["C"].width = 18

# Key insight callout
ws1["E4"] = "Key Insight"
ws1["E4"].font = LABEL_FONT
ws1["E5"] = "=B7/B6"
ws1["E5"].number_format = "0.0%"
ws1["E5"].font = BIG_STAT_FONT
ws1["E6"] = "of 'Delivered'-marked orders actually reached the customer"
ws1["E6"].font = STAT_CAPTION_FONT
ws1["E6"].alignment = Alignment(wrap_text=True)
ws1.merge_cells("E6:G7")
ws1.column_dimensions["E"].width = 10

chart1 = BarChart()
chart1.title = "Status Integrity Funnel"
chart1.y_axis.title = "Orders"
data = Reference(ws1, min_col=2, min_row=4, max_row=9)
cats = Reference(ws1, min_col=1, min_row=5, max_row=9)
chart1.add_data(data, titles_from_data=True)
chart1.set_categories(cats)
chart1.width = 16
chart1.height = 9
ws1.add_chart(chart1, "A11")

# =====================================================================
# Sheet: Pivot - Complaint & OTP Analysis
# =====================================================================
ws2 = wb.create_sheet("Pivot - Complaint & OTP")
ws2["A1"] = "Complaint Mix & OTP/Photo Effectiveness"
ws2["A1"].font = TITLE_FONT

ws2["A3"] = "Complaint Type Breakdown"
ws2["A3"].font = LABEL_FONT
headers2 = ["Complaint Type", "Orders", "% of Total", "Repeat Rate (30d)"]
for j, h in enumerate(headers2, start=1):
    c = ws2.cell(row=4, column=j, value=h)
    c.font = HEADER_FONT
    c.fill = HEADER_FILL

ct = col_letter("complaint_type")
rep = col_letter("repeat_order_30d")
complaint_types = ["none", "food_not_picked_up", "marked_delivered_not_received"]
for i, cval in enumerate(complaint_types, start=5):
    ws2.cell(row=i, column=1, value=cval).border = BORDER
    ws2.cell(row=i, column=2, value=f'=COUNTIF({rd}{ct}2:{ct}{LAST_ROW},A{i})').border = BORDER
    ws2.cell(row=i, column=3, value=f"=B{i}/SUM($B$5:$B$7)").border = BORDER
    ws2.cell(row=i, column=3).number_format = "0.0%"
    ws2.cell(row=i, column=4, value=f'=AVERAGEIFS({rd}{rep}2:{rep}{LAST_ROW},{rd}{ct}2:{ct}{LAST_ROW},A{i})').border = BORDER
    ws2.cell(row=i, column=4).number_format = "0.0%"

ws2["A9"] = "OTP/Photo Requirement vs Non-Receipt Rate"
ws2["A9"].font = LABEL_FONT
ws2["A9"].alignment = Alignment(wrap_text=False)
headers3 = ["OTP/Photo Required?", "Orders (food picked up)", "Non-Receipt Cases", "Non-Receipt Rate"]
for j, h in enumerate(headers3, start=1):
    c = ws2.cell(row=10, column=j, value=h)
    c.font = HEADER_FONT
    c.fill = HEADER_FILL

otp = col_letter("otp_or_photo_required")
afp2 = col_letter("actual_food_picked_up")
cro2 = col_letter("customer_received_order")
for i, (label, val) in enumerate([("No", 0), ("Yes", 1)], start=11):
    ws2.cell(row=i, column=1, value=label).border = BORDER
    ws2.cell(row=i, column=2, value=f'=COUNTIFS({rd}{otp}2:{otp}{LAST_ROW},{val},{rd}{afp2}2:{afp2}{LAST_ROW},1)').border = BORDER
    ws2.cell(row=i, column=3, value=f'=COUNTIFS({rd}{otp}2:{otp}{LAST_ROW},{val},{rd}{afp2}2:{afp2}{LAST_ROW},1,{rd}{cro2}2:{cro2}{LAST_ROW},0)').border = BORDER
    ws2.cell(row=i, column=4, value=f"=C{i}/B{i}").border = BORDER
    ws2.cell(row=i, column=4).number_format = "0.0%"

for col, w in zip("ABCD", [22, 20, 18, 16]):
    ws2.column_dimensions[col].width = w

chart2 = BarChart()
chart2.title = "Non-Receipt Rate: OTP/Photo Required vs Not"
chart2.y_axis.title = "Non-Receipt Rate"
data2 = Reference(ws2, min_col=4, min_row=10, max_row=12)
cats2 = Reference(ws2, min_col=1, min_row=11, max_row=12)
chart2.add_data(data2, titles_from_data=True)
chart2.set_categories(cats2)
chart2.width = 14
chart2.height = 8
ws2.add_chart(chart2, "A15")

# =====================================================================
# Sheet: Pivot - Support Ops
# =====================================================================
ws3 = wb.create_sheet("Pivot - Support Ops")
ws3["A1"] = "Support Operations: Transfers vs Resolution Time & CSAT"
ws3["A1"].font = TITLE_FONT

headers4 = ["Agent Transfers", "Cases", "Avg Resolution (hrs)", "Avg CSAT"]
for j, h in enumerate(headers4, start=1):
    c = ws3.cell(row=3, column=j, value=h)
    c.font = HEADER_FONT
    c.fill = HEADER_FILL

at = col_letter("agent_transfers")
rrh = col_letter("refund_resolution_hours")
csat = col_letter("csat_score")
cf = col_letter("complaint_filed")
for i, tval in enumerate([0, 1, 2, 3], start=4):
    ws3.cell(row=i, column=1, value=tval).border = BORDER
    ws3.cell(row=i, column=2, value=f'=COUNTIFS({rd}{at}2:{at}{LAST_ROW},A{i},{rd}{cf}2:{cf}{LAST_ROW},1)').border = BORDER
    ws3.cell(row=i, column=3, value=f'=AVERAGEIFS({rd}{rrh}2:{rrh}{LAST_ROW},{rd}{at}2:{at}{LAST_ROW},A{i},{rd}{cf}2:{cf}{LAST_ROW},1)').border = BORDER
    ws3.cell(row=i, column=3).number_format = "0.0"
    ws3.cell(row=i, column=4, value=f'=AVERAGEIFS({rd}{csat}2:{csat}{LAST_ROW},{rd}{at}2:{at}{LAST_ROW},A{i},{rd}{cf}2:{cf}{LAST_ROW},1)').border = BORDER
    ws3.cell(row=i, column=4).number_format = "0.00"

for col, w in zip("ABCD", [16, 10, 20, 12]):
    ws3.column_dimensions[col].width = w

chart3 = BarChart()
chart3.title = "Resolution Time by Number of Agent Transfers"
chart3.y_axis.title = "Avg Resolution (hrs)"
data3 = Reference(ws3, min_col=3, min_row=3, max_row=7)
cats3 = Reference(ws3, min_col=1, min_row=4, max_row=7)
chart3.add_data(data3, titles_from_data=True)
chart3.set_categories(cats3)
chart3.width = 14
chart3.height = 8
ws3.add_chart(chart3, "A9")

# =====================================================================
# Sheet: Dashboard
# =====================================================================
ws4 = wb.create_sheet("Dashboard", 0)
ws4.sheet_view.showGridLines = False
ws4["B2"] = "Zomato Order Status Integrity — RCA Dashboard"
ws4["B2"].font = Font(name=FONT, bold=True, size=20, color="990011")
ws4["B3"] = "Live formulas pulling from Raw Data — change inputs there and every number below updates"
ws4["B3"].font = SUBTITLE_FONT

kpis = [
    ("Delivered-mark accuracy", "='Pivot - Status Funnel'!E5", "0.0%", "% of 'Delivered' marks where customer actually received the order"),
    ("False-pickup rate", "=COUNTIF('Raw Data'!G2:G6001,0)/COUNTA('Raw Data'!A2:A6001)", "0.0%", "Orders marked picked up that weren't actually picked up"),
    ("Marked-delivered despite no receipt", "=COUNTIFS('Raw Data'!I2:I6001,0,'Raw Data'!J2:J6001,1)/COUNTIF('Raw Data'!I2:I6001,0)", "0.0%", "Of non-receipt cases, % still marked 'Delivered'"),
    ("Repeat-rate gap", "='Pivot - Complaint & OTP'!D5-AVERAGE('Pivot - Complaint & OTP'!D6:D7)", "0.0%", "30-day repeat-rate gap vs. affected customers"),
]

col_positions = [("B", "E"), ("F", "I"), ("J", "M"), ("N", "Q")]
for (label, formula, fmt, caption), (c1, c2) in zip(kpis, col_positions):
    ws4[f"{c1}5"] = label
    ws4[f"{c1}5"].font = LABEL_FONT
    ws4[f"{c1}6"] = formula
    ws4[f"{c1}6"].font = BIG_STAT_FONT
    ws4[f"{c1}6"].number_format = fmt
    ws4.merge_cells(f"{c1}7:{c2}9")
    ws4[f"{c1}7"] = caption
    ws4[f"{c1}7"].font = STAT_CAPTION_FONT
    ws4[f"{c1}7"].alignment = Alignment(wrap_text=True, vertical="top")

ws4["B11"] = "Root Cause (one line)"
ws4["B11"].font = LABEL_FONT
ws4["B12"] = ("Pickup and delivery status are self-attested by the delivery partner with no independent "
              "geofence validation gate; the existing OTP/photo safeguard reduces but does not eliminate "
              "false status marks, and there is no escalation path for partners who can't locate a restaurant.")
ws4["B12"].alignment = Alignment(wrap_text=True, vertical="top")
ws4.merge_cells("B12:Q14")

for col, w in zip("BCDEFGHIJKLMNOPQ", [12]*17):
    ws4.column_dimensions[col].width = w

wb.save("rca_dashboard.xlsx")
print("saved")
