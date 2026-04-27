"""
Script 5: Defect Pattern Identifier
=====================================
Reads a defect/bug CSV (produced by the test-data generator or exported from
a bug tracker) and surfaces patterns such as:

  * Which modules have the highest defect density
  * Severity distribution and critical-defect hot-spots
  * Average resolution time per severity
  * Defect arrival rate over time (weekly trend)
  * Open vs closed ratio
  * Testers / assignees with the most open defects

Usage:
    python 5_defect_pattern_identifier.py                          # default data/defects.csv
    python 5_defect_pattern_identifier.py --file ../data/defects.csv
"""

import argparse
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

SEVERITY_ORDER = ["Critical", "High", "Medium", "Low"]
BAR_WIDTH      = 30     # characters for ASCII bar charts


# ── Loaders ───────────────────────────────────────────────────────────────────

def load_defects(filepath: str) -> pd.DataFrame:
    df = pd.read_csv(filepath, dtype=str)
    # Normalise column names to lowercase-underscore
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Parse dates
    for col in ["found_date", "resolved_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    return df


# ── Analysis helpers ──────────────────────────────────────────────────────────

def ascii_bar(value: int, max_value: int, width: int = BAR_WIDTH) -> str:
    if max_value == 0:
        return ""
    filled = int(value / max_value * width)
    return "█" * filled + "░" * (width - filled)


def module_defect_density(df: pd.DataFrame) -> pd.DataFrame:
    if "module" not in df.columns:
        return pd.DataFrame()
    counts = df["module"].value_counts().reset_index()
    counts.columns = ["module", "total_defects"]
    critical = (
        df[df.get("severity", pd.Series()) == "Critical"]
        .groupby("module")
        .size()
        .reset_index(name="critical")
    ) if "severity" in df.columns else pd.DataFrame(columns=["module", "critical"])
    result = counts.merge(critical, on="module", how="left").fillna(0)
    result["critical"] = result["critical"].astype(int)
    return result.sort_values("total_defects", ascending=False)


def severity_distribution(df: pd.DataFrame) -> dict[str, int]:
    if "severity" not in df.columns:
        return {}
    dist = df["severity"].value_counts().to_dict()
    return {s: dist.get(s, 0) for s in SEVERITY_ORDER}


def resolution_time_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Average resolution time (days) per severity."""
    if not {"found_date", "resolved_date", "severity"}.issubset(df.columns):
        return pd.DataFrame()
    resolved = df.dropna(subset=["found_date", "resolved_date"]).copy()
    resolved["resolution_days"] = (resolved["resolved_date"] - resolved["found_date"]).dt.days
    resolved = resolved[resolved["resolution_days"] >= 0]
    stats = (
        resolved.groupby("severity")["resolution_days"]
        .agg(count="count", mean="mean", median="median", max="max")
        .round(1)
        .reset_index()
    )
    # Sort by severity
    sev_order = {s: i for i, s in enumerate(SEVERITY_ORDER)}
    stats["_ord"] = stats["severity"].map(sev_order).fillna(99)
    return stats.sort_values("_ord").drop(columns="_ord").reset_index(drop=True)


def weekly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Count defects found per ISO week."""
    if "found_date" not in df.columns:
        return pd.DataFrame()
    df2 = df.dropna(subset=["found_date"]).copy()
    df2["week"] = df2["found_date"].dt.to_period("W").astype(str)
    trend = df2.groupby("week").size().reset_index(name="defects_found")
    return trend.tail(12)   # last 12 weeks


def open_vs_closed(df: pd.DataFrame) -> dict[str, int]:
    if "status" not in df.columns:
        return {}
    status_map: dict[str, str] = {}
    for s in df["status"].unique():
        s_str = str(s).lower()
        if "close" in s_str or "resolve" in s_str or "fixed" in s_str:
            status_map[s] = "Closed"
        else:
            status_map[s] = "Open"
    df2 = df.copy()
    df2["_bucket"] = df2["status"].map(status_map)
    counts = df2["_bucket"].value_counts().to_dict()
    return {"Open": counts.get("Open", 0), "Closed": counts.get("Closed", 0)}


def top_assignees_open(df: pd.DataFrame, top_n: int = 5) -> pd.DataFrame:
    """People with the most open defects."""
    if not {"assigned_to", "status"}.issubset(df.columns):
        return pd.DataFrame()
    open_df = df[~df["status"].str.lower().isin(["closed", "resolved", "fixed"])].copy()
    counts  = open_df["assigned_to"].value_counts().head(top_n).reset_index()
    counts.columns = ["assignee", "open_defects"]
    return counts


# ── Report ────────────────────────────────────────────────────────────────────

def print_report(df: pd.DataFrame, filepath: str) -> None:
    sep = "=" * 65
    print(f"\n{sep}")
    print("  DEFECT PATTERN ANALYSIS REPORT")
    print(f"  Source   : {filepath}")
    print(f"  Records  : {len(df)}")
    print(f"  Run time : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(sep)

    # ── 1. Module Density
    mod_df = module_defect_density(df)
    if not mod_df.empty:
        print(f"\n{'─'*65}")
        print("  [1] DEFECTS BY MODULE")
        print(f"{'─'*65}")
        max_val = mod_df["total_defects"].max()
        for _, row in mod_df.iterrows():
            bar = ascii_bar(row["total_defects"], max_val)
            crit_tag = f"  ⚠ {row['critical']} critical" if row["critical"] > 0 else ""
            print(f"  {row['module']:<22} {row['total_defects']:>3}  {bar}{crit_tag}")

    # ── 2. Severity Distribution
    sev_dist = severity_distribution(df)
    if sev_dist:
        print(f"\n{'─'*65}")
        print("  [2] SEVERITY DISTRIBUTION")
        print(f"{'─'*65}")
        max_val = max(sev_dist.values()) or 1
        sev_colours = {"Critical": "\033[91m", "High": "\033[93m", "Medium": "\033[94m", "Low": "\033[92m"}
        reset = "\033[0m"
        for sev in SEVERITY_ORDER:
            cnt = sev_dist.get(sev, 0)
            bar = ascii_bar(cnt, max_val)
            colour = sev_colours.get(sev, "")
            print(f"  {colour}{sev:<12}{reset}  {cnt:>4}  {colour}{bar}{reset}")

    # ── 3. Resolution Time
    res_df = resolution_time_stats(df)
    if not res_df.empty:
        print(f"\n{'─'*65}")
        print("  [3] RESOLUTION TIME (days) BY SEVERITY")
        print(f"{'─'*65}")
        header = f"  {'Severity':<12} {'Count':>6} {'Mean':>8} {'Median':>8} {'Max':>6}"
        print(header)
        print(f"  {'─'*50}")
        for _, row in res_df.iterrows():
            print(f"  {row['severity']:<12} {int(row['count']):>6} {row['mean']:>8.1f} {row['median']:>8.1f} {int(row['max']):>6}")

    # ── 4. Weekly Trend
    trend_df = weekly_trend(df)
    if not trend_df.empty:
        print(f"\n{'─'*65}")
        print("  [4] WEEKLY DEFECT ARRIVAL TREND  (last 12 weeks)")
        print(f"{'─'*65}")
        max_val = trend_df["defects_found"].max()
        for _, row in trend_df.iterrows():
            bar = ascii_bar(row["defects_found"], max_val, width=20)
            print(f"  {row['week']}  {row['defects_found']:>3}  {bar}")

    # ── 5. Open vs Closed
    ovc = open_vs_closed(df)
    if ovc:
        print(f"\n{'─'*65}")
        print("  [5] OPEN vs CLOSED")
        print(f"{'─'*65}")
        total = sum(ovc.values()) or 1
        for bucket, cnt in ovc.items():
            pct = cnt / total * 100
            bar = ascii_bar(cnt, total)
            print(f"  {bucket:<10} {cnt:>4}  ({pct:5.1f}%)  {bar}")

    # ── 6. Top Assignees with Open Defects
    assignee_df = top_assignees_open(df)
    if not assignee_df.empty:
        print(f"\n{'─'*65}")
        print("  [6] TOP ASSIGNEES WITH OPEN DEFECTS")
        print(f"{'─'*65}")
        max_val = assignee_df["open_defects"].max()
        for _, row in assignee_df.iterrows():
            bar = ascii_bar(row["open_defects"], max_val, width=20)
            print(f"  {row['assignee']:<30} {row['open_defects']:>3}  {bar}")

    # ── Export summary
    summary_path = os.path.join(DATA_DIR, "defect_pattern_summary.csv")
    if not mod_df.empty:
        mod_df.to_csv(summary_path, index=False)
        print(f"\n  Module summary exported → {summary_path}")

    print(f"{sep}\n")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Identify defect patterns in a bug-tracking CSV")
    parser.add_argument("--file", default=os.path.join(DATA_DIR, "defects.csv"), help="Path to defect CSV file")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"\n[ERROR] Defect file not found: {args.file}")
        print("  Run '1_test_data_generator.py' first to create sample data.\n")
        sys.exit(1)

    df = load_defects(args.file)
    print_report(df, args.file)
