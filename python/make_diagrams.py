"""make_diagrams.py - ER / star-schema diagram and a dashboard LAYOUT PREVIEW (matplotlib, not a Power BI export)."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
P, DOCS = ROOT / "data" / "processed", ROOT / "docs"
DOCS.mkdir(exist_ok=True)
NAVY, TEAL, GREY = "#1F3A5F", "#2A9D8F", "#F4F6F8"


def table_box(ax, x, y, w, title, cols, color):
    h = 0.34 + 0.3 * len(cols)
    ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="round,pad=0.02", fc="white", ec=color, lw=2))
    ax.add_patch(FancyBboxPatch((x, y - 0.34), w, 0.34, boxstyle="round,pad=0.02", fc=color, ec=color))
    ax.text(x + w / 2, y - 0.17, title, ha="center", va="center", color="white", fontsize=10, fontweight="bold")
    for i, c in enumerate(cols):
        ax.text(x + 0.12, y - 0.34 - 0.3 * (i + 0.5), c, va="center", fontsize=8, family="monospace")
    return (x, y, w, h)


def er():
    fig, ax = plt.subplots(figsize=(13, 7)); ax.set_xlim(0, 13); ax.set_ylim(0.2, 7.8); ax.axis("off")
    ax.text(6.5, 7.65, "Personal Expense Tracker - Star Schema (Oracle)", ha="center", fontsize=14, fontweight="bold", color=NAVY)
    table_box(ax, 4.5, 7.2, 4.0, "FACT_EXPENSE", ["PK expense_id", "UK txn_id", "FK date_key", "   txn_date", "FK category_id", "   description",
              "   amount  (>0)", "   txn_type  EXPENSE|REFUND", "   payment_mode", "   category_source", "   signed_amount (virtual)"], TEAL)
    table_box(ax, 0.3, 7.2, 3.3, "DIM_CATEGORY", ["PK category_id", "UK category_name", "   is_essential"], NAVY)
    table_box(ax, 9.4, 7.2, 3.4, "DIM_DATE", ["PK date_key (YYYYMMDD)", "UK full_date", "   year_num / quarter_num", "   month_num / month_name",
              "   month_start / month_end", "   day_of_month / day_name", "   is_month_end", "   is_weekend"], NAVY)
    table_box(ax, 0.3, 4.4, 3.3, "BUDGET", ["PK budget_id", "FK category_id", "   month_start", "   budget_amount", "UK (category_id, month_start)"], "#E9A23B")
    table_box(ax, 4.5, 2.9, 3.3, "BUDGET_OVERALL", ["PK month_start", "   budget_amount"], "#E9A23B")
    table_box(ax, 9.4, 4.0, 3.4, "BUDGET_ALERT (PL/SQL output)", ["PK alert_id", "   month_start", "   scope  CATEGORY|OVERALL", "FK category_id (null=overall)",
              "   budget_amount", "   actual_spend", "   overspend_amount", "   pct_used", "   status  WARNING|BREACH"], "#C0392B")
    def link(a, b, la, lb):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-", color="#555", lw=1.6))
        ax.text(a[0] - 0.25, a[1] + 0.08, la, fontsize=9, fontweight="bold"); ax.text(b[0] + 0.05, b[1] + 0.08, lb, fontsize=9, fontweight="bold")
    link((4.5, 6.2), (3.6, 6.2), "N", "1")      # fact N:1 category
    link((8.5, 6.2), (9.4, 6.2), "N", "1")      # fact N:1 date
    link((1.95, 4.4), (1.95, 5.5), "N", "1")    # budget N:1 category
    ax.text(0.3, 1.55, "Notes\n"
            "- BUDGET_ALERT.category_id -> DIM_CATEGORY (FK); BUDGET_OVERALL has no category (one cap per month).\n"
            "- Facts join budgets by month, not by key: txn_date >= month_start AND txn_date < ADD_MONTHS(month_start, 1).\n"
            "- pkg_budget.run_budget_check reads FACT_EXPENSE + BUDGET + BUDGET_OVERALL and writes BUDGET_ALERT.\n"
            "- signed_amount = -amount for REFUND, +amount for EXPENSE, so refunds reduce net spend everywhere.",
            fontsize=8.5, color=NAVY, va="top", linespacing=1.6)
    fig.savefig(DOCS / "er_star_schema.png", dpi=160, bbox_inches="tight"); plt.close(fig)


def preview():
    ms = pd.read_csv(P / "monthly_summary.csv"); cm = pd.read_csv(P / "category_month_summary.csv")
    cat = cm.groupby("category_name").net_spend.sum().sort_values(ascending=False)
    al = pd.read_csv(P / "expected_budget_alerts.csv")
    fig = plt.figure(figsize=(14, 8), facecolor=GREY)
    fig.suptitle("Dashboard LAYOUT PREVIEW (matplotlib) - the real Power BI page is built from docs/powerbi_build_guide.md",
                 fontsize=11, color="#7a1f1f", y=0.985)
    kp = [("Net Spend", f"₹{ms.net_spend.sum():,.0f}"), ("Gross Spend", f"₹{ms.gross_spend.sum():,.0f}"), ("Refunds", f"₹{ms.refunds.sum():,.0f}"),
          ("Avg Monthly Spend", f"₹{ms.net_spend.mean():,.0f}"), ("Budget Breaches", f"{(al.status == 'BREACH').sum()}"),
          ("Uncategorised %", f"{cat.get('Uncategorised', 0) / cat.sum() * 100:.1f}%")]
    for i, (t, v) in enumerate(kp):
        ax = fig.add_axes([0.04 + i * 0.158, 0.84, 0.145, 0.10]); ax.set_facecolor("white"); ax.set_xticks([]); ax.set_yticks([])
        ax.text(0.5, 0.66, v, ha="center", fontsize=17, fontweight="bold", color=NAVY); ax.text(0.5, 0.2, t, ha="center", fontsize=9, color="#555")
    a1 = fig.add_axes([0.04, 0.40, 0.46, 0.38]); a1.plot(ms.month, ms.net_spend, marker="o", color=TEAL, lw=2.5)
    a1.axhline(26000, color="#C0392B", ls="--", lw=1); a1.text(0.1, 26200, "Overall budget 26,000", color="#C0392B", fontsize=8)
    a1.set_title("Monthly net spend (trend line)", fontsize=10, loc="left"); a1.tick_params(axis="x", labelrotation=45, labelsize=8)
    a2 = fig.add_axes([0.56, 0.36, 0.40, 0.44]); a2.pie(cat.clip(lower=0), labels=cat.index, autopct="%1.0f%%", textprops={"fontsize": 7}, startangle=90)
    a2.set_title("Spend by category (pie)", fontsize=10, loc="left")
    last = cm[cm.month == "2025-12"].set_index("category_name").net_spend
    bud = pd.Series(__import__("clean_categorise").MONTHLY_BUDGET)
    a3 = fig.add_axes([0.04, 0.06, 0.92, 0.22]); idx = list(bud.index); xs = range(len(idx))
    a3.bar([x - 0.2 for x in xs], bud[idx], 0.4, label="Budget", color="#B0BEC5")
    a3.bar([x + 0.2 for x in xs], [last.get(c, 0) for c in idx], 0.4, label="Actual (Dec 2025)",
           color=["#C0392B" if last.get(c, 0) > bud[c] else TEAL for c in idx])
    a3.set_xticks(list(xs)); a3.set_xticklabels(idx, fontsize=8); a3.legend(fontsize=8); a3.set_title("Budget vs actual (red = breach)", fontsize=10, loc="left")
    fig.savefig(DOCS / "dashboard_layout_preview.png", dpi=140, facecolor=GREY); plt.close(fig)


if __name__ == "__main__":
    er(); preview(); print("diagrams written to docs/")
