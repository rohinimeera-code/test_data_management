"""
Script 2: CSV / Excel Data Parser
===================================
Reads CSV and Excel files produced by the data generator (or any test data
file), performs data quality checks, transforms fields, and exports a clean
summary report.

Checks performed
----------------
* Missing / null values per column
* Duplicate record detection
* Data-type validation (dates, numeric ranges, email format)
* Value distribution summary for categorical columns

Usage:
    python 2_csv_excel_parser.py                        # uses default data/users.csv
    python 2_csv_excel_parser.py --file ../data/orders.csv
    python 2_csv_excel_parser.py --file ../data/test_data_combined.xlsx --sheet Orders
"""

import argparse
import os
import re
import sys
from datetime import datetime

import pandas as pd
from tabulate import tabulate

DATA_DIR   = os.path.join(os.path.dirname(__file__), "..", "data")
REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

EMAIL_RE   = re.compile(r"^[\w.\-+]+@[\w\-]+\.[a-z]{2,}$", re.IGNORECASE)
DATE_FMT   = "%Y-%m-%d"


# ── Loaders ───────────────────────────────────────────────────────────────────

def load_file(filepath: str, sheet: str | None = None) -> pd.DataFrame:
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(filepath, dtype=str)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(filepath, sheet_name=sheet or 0, dtype=str)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    print(f"\n  Loaded  : {filepath}")
    print(f"  Sheet   : {sheet or 'N/A'}")
    print(f"  Shape   : {df.shape[0]} rows × {df.shape[1]} columns")
    return df


# ── Checks ────────────────────────────────────────────────────────────────────

def check_nulls(df: pd.DataFrame) -> pd.DataFrame:
    null_counts = df.isnull().sum() + (df == "").sum()
    result = pd.DataFrame({
        "column":        null_counts.index,
        "null_count":    null_counts.values,
        "null_pct":      (null_counts.values / len(df) * 100).round(2),
    })
    return result[result["null_count"] > 0].reset_index(drop=True)


def check_duplicates(df: pd.DataFrame, id_col: str | None = None) -> dict:
    full_dupes = df.duplicated().sum()
    id_dupes   = 0
    if id_col and id_col in df.columns:
        id_dupes = df[id_col].duplicated().sum()
    return {"full_row_duplicates": int(full_dupes), "id_duplicates": int(id_dupes)}


def validate_email_column(df: pd.DataFrame, col: str = "email") -> int:
    if col not in df.columns:
        return -1
    invalid = df[col].dropna().apply(lambda x: not bool(EMAIL_RE.match(str(x).strip()))).sum()
    return int(invalid)


def validate_date_column(df: pd.DataFrame, col: str) -> int:
    if col not in df.columns:
        return -1
    def _bad(v):
        try:
            datetime.strptime(str(v).strip(), DATE_FMT)
            return False
        except ValueError:
            return True
    return int(df[col].dropna().apply(_bad).sum())


def numeric_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return describe() for numeric-like columns."""
    numeric_cols = []
    for col in df.columns:
        try:
            pd.to_numeric(df[col])
            numeric_cols.append(col)
        except (ValueError, TypeError):
            pass
    if not numeric_cols:
        return pd.DataFrame()
    num_df = df[numeric_cols].apply(pd.to_numeric, errors="coerce")
    return num_df.describe().T.round(2)


def categorical_distribution(df: pd.DataFrame, max_unique: int = 10) -> dict[str, pd.Series]:
    """Value counts for low-cardinality (categorical) columns."""
    dist = {}
    for col in df.columns:
        n_unique = df[col].nunique()
        if 1 < n_unique <= max_unique:
            dist[col] = df[col].value_counts()
    return dist


# ── Report ────────────────────────────────────────────────────────────────────

def detect_id_column(df: pd.DataFrame) -> str | None:
    for col in df.columns:
        if "id" in col.lower():
            return col
    return None


def run_analysis(filepath: str, sheet: str | None = None) -> None:
    sep = "=" * 60

    print(f"\n{sep}")
    print("  CSV / EXCEL DATA PARSER & QUALITY REPORT")
    print(sep)

    df = load_file(filepath, sheet)
    id_col = detect_id_column(df)

    # 1. Null check
    print(f"\n{'─'*60}")
    print("  [1] NULL / MISSING VALUES")
    print(f"{'─'*60}")
    null_report = check_nulls(df)
    if null_report.empty:
        print("  ✓ No missing values found.")
    else:
        print(tabulate(null_report, headers="keys", tablefmt="rounded_outline", showindex=False))

    # 2. Duplicate check
    print(f"\n{'─'*60}")
    print("  [2] DUPLICATE RECORDS")
    print(f"{'─'*60}")
    dupe_info = check_duplicates(df, id_col)
    print(f"  Full-row duplicates : {dupe_info['full_row_duplicates']}")
    if id_col:
        print(f"  ID column ({id_col}) dupes : {dupe_info['id_duplicates']}")

    # 3. Email validation
    if "email" in df.columns:
        print(f"\n{'─'*60}")
        print("  [3] EMAIL FORMAT VALIDATION")
        print(f"{'─'*60}")
        invalid_emails = validate_email_column(df)
        if invalid_emails == 0:
            print("  ✓ All email addresses are valid.")
        else:
            print(f"  ✗ {invalid_emails} invalid email address(es) found.")

    # 4. Date validation
    date_cols = [c for c in df.columns if "date" in c.lower()]
    if date_cols:
        print(f"\n{'─'*60}")
        print("  [4] DATE FORMAT VALIDATION  (expected: YYYY-MM-DD)")
        print(f"{'─'*60}")
        for col in date_cols:
            bad = validate_date_column(df, col)
            if bad == 0:
                print(f"  ✓ {col:<25} — all dates valid")
            elif bad == -1:
                print(f"  - {col:<25} — column not found")
            else:
                print(f"  ✗ {col:<25} — {bad} invalid date(s)")

    # 5. Numeric summary
    num_summary = numeric_summary(df)
    if not num_summary.empty:
        print(f"\n{'─'*60}")
        print("  [5] NUMERIC COLUMN STATISTICS")
        print(f"{'─'*60}")
        print(tabulate(num_summary, headers="keys", tablefmt="rounded_outline", floatfmt=".2f"))

    # 6. Categorical distribution
    cat_dist = categorical_distribution(df)
    if cat_dist:
        print(f"\n{'─'*60}")
        print("  [6] CATEGORICAL VALUE DISTRIBUTION")
        print(f"{'─'*60}")
        for col, counts in cat_dist.items():
            print(f"\n  ▸ {col}")
            for val, cnt in counts.items():
                bar = "█" * int(cnt / counts.max() * 20)
                print(f"    {str(val):<20} {cnt:>5}  {bar}")

    # 7. Export cleaned CSV
    out_name = os.path.splitext(os.path.basename(filepath))[0] + "_cleaned.csv"
    out_path = os.path.join(REPORT_DIR, out_name)
    df.dropna(how="all").drop_duplicates().to_csv(out_path, index=False)
    print(f"\n{'─'*60}")
    print(f"  [7] Cleaned data exported → {out_path}")
    print(f"{sep}\n")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse and validate CSV / Excel test data files")
    parser.add_argument("--file",  default=os.path.join(DATA_DIR, "users.csv"), help="Path to CSV or Excel file")
    parser.add_argument("--sheet", default=None, help="Sheet name (Excel files only)")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"\n[ERROR] File not found: {args.file}")
        print("  Run '1_test_data_generator.py' first to create sample data.\n")
        sys.exit(1)

    run_analysis(args.file, args.sheet)
