"""
Script 3: Bulk Data Validator — Firebase Firestore
====================================================
Reads records from a local CSV file and validates them against documents stored
in a Firebase Firestore collection.  Produces a mismatch report highlighting
fields that differ between the source (CSV) and the database (Firestore).

Modes
-----
* LIVE   — connects to a real Firebase project using a service-account key.
* MOCK   — simulates a Firestore collection so the script runs without any
           Firebase credentials (great for demos / CI environments).

Setup for LIVE mode
-------------------
1. Go to Firebase Console → Project Settings → Service Accounts
2. Click "Generate new private key" and save as  config/firebase_service_account.json
3. Run:  python 3_bulk_data_validator.py --mode live

Usage
-----
    python 3_bulk_data_validator.py                         # mock mode
    python 3_bulk_data_validator.py --mode live             # live Firebase
    python 3_bulk_data_validator.py --file ../data/users.csv --collection users
"""

import argparse
import json
import os
import sys
from datetime import datetime

import pandas as pd
from tabulate import tabulate

DATA_DIR    = os.path.join(os.path.dirname(__file__), "..", "data")
CONFIG_DIR  = os.path.join(os.path.dirname(__file__), "..", "config")
SA_KEY_PATH = os.path.join(CONFIG_DIR, "firebase_service_account.json")

FIELDS_TO_VALIDATE = ["name", "email", "status", "country"]   # subset to compare


# ── Firebase helpers ──────────────────────────────────────────────────────────

def init_firebase() -> object:
    """Initialise Firebase Admin SDK and return a Firestore client."""
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError:
        print("[ERROR] firebase-admin is not installed. Run:  pip install firebase-admin")
        sys.exit(1)

    if not os.path.exists(SA_KEY_PATH):
        print(f"[ERROR] Service-account key not found at: {SA_KEY_PATH}")
        print("  Download it from Firebase Console → Project Settings → Service Accounts")
        sys.exit(1)

    if not firebase_admin._apps:
        cred = credentials.Certificate(SA_KEY_PATH)
        firebase_admin.initialize_app(cred)

    print("  ✓ Firebase initialised successfully.")
    return firestore.client()


def fetch_firestore_records(db, collection: str) -> dict[str, dict]:
    """Fetch all documents from a Firestore collection keyed by document ID."""
    docs = db.collection(collection).stream()
    records = {}
    for doc in docs:
        records[doc.id] = doc.to_dict()
    print(f"  ✓ Fetched {len(records)} documents from '{collection}' collection.")
    return records


# ── Mock Firebase ─────────────────────────────────────────────────────────────

def build_mock_firestore(df: pd.DataFrame) -> dict[str, dict]:
    """
    Simulate a Firestore collection from the CSV data.
    Randomly mutates ~15 % of records to create deliberate mismatches
    so the validator has something interesting to report.
    """
    import random
    random.seed(99)

    mock_db = {}
    id_col = next((c for c in df.columns if "id" in c.lower()), df.columns[0])

    status_options = ["active", "inactive", "pending", "suspended"]
    country_options = ["US", "GB", "IN", "DE", "FR", "AU", "CA"]

    for _, row in df.iterrows():
        record = row.to_dict()
        doc_id = str(record.get(id_col, ""))
        mock_db[doc_id] = dict(record)

        # Introduce mismatches in ~15 % of records
        if random.random() < 0.15:
            field = random.choice(FIELDS_TO_VALIDATE)
            if field == "status":
                mock_db[doc_id][field] = random.choice(status_options)
            elif field == "country":
                mock_db[doc_id][field] = random.choice(country_options)
            elif field == "email":
                mock_db[doc_id][field] = mock_db[doc_id][field].replace("@", "_old@")
            else:
                mock_db[doc_id][field] = mock_db[doc_id][field] + " [stale]"

    print(f"  ✓ Mock Firestore built: {len(mock_db)} documents (with deliberate mismatches).")
    return mock_db


# ── Validator ─────────────────────────────────────────────────────────────────

def validate_records(
    csv_df: pd.DataFrame,
    db_records: dict[str, dict],
    id_col: str,
    fields: list[str],
) -> pd.DataFrame:
    """
    Compare CSV rows against Firestore documents field-by-field.
    Returns a DataFrame of mismatches.
    """
    mismatches = []

    for _, row in csv_df.iterrows():
        record_id = str(row.get(id_col, ""))
        db_doc    = db_records.get(record_id)

        if db_doc is None:
            mismatches.append({
                "record_id":  record_id,
                "field":      "—",
                "csv_value":  "—",
                "db_value":   "NOT FOUND IN DB",
                "issue":      "missing_in_db",
            })
            continue

        for field in fields:
            csv_val = str(row.get(field, "")).strip()
            db_val  = str(db_doc.get(field, "")).strip()
            if csv_val != db_val:
                mismatches.append({
                    "record_id":  record_id,
                    "field":      field,
                    "csv_value":  csv_val,
                    "db_value":   db_val,
                    "issue":      "value_mismatch",
                })

    return pd.DataFrame(mismatches)


# ── Report ────────────────────────────────────────────────────────────────────

def print_report(mismatch_df: pd.DataFrame, total: int, mode: str) -> None:
    sep = "=" * 65
    print(f"\n{sep}")
    print("  BULK DATA VALIDATION REPORT — Firebase Firestore")
    print(f"  Mode     : {'🔴 LIVE' if mode == 'live' else '🟡 MOCK (demo)'}")
    print(f"  Run time : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(sep)

    matched = total - len(mismatch_df["record_id"].unique()) if not mismatch_df.empty else total
    print(f"\n  Total records checked : {total}")
    print(f"  ✓ Fully matched       : {matched}")
    print(f"  ✗ Records with issues : {len(mismatch_df['record_id'].unique()) if not mismatch_df.empty else 0}")

    if mismatch_df.empty:
        print("\n  🎉 All records match the database perfectly!")
    else:
        print(f"\n{'─'*65}")
        print("  MISMATCH DETAILS")
        print(f"{'─'*65}")
        print(tabulate(mismatch_df.head(30), headers="keys", tablefmt="rounded_outline", showindex=False))

        if len(mismatch_df) > 30:
            print(f"  … and {len(mismatch_df) - 30} more rows (see exported report)")

        # Field breakdown
        print(f"\n{'─'*65}")
        print("  MISMATCHES BY FIELD")
        print(f"{'─'*65}")
        by_field = mismatch_df["field"].value_counts()
        for field, cnt in by_field.items():
            print(f"  {field:<25} {cnt:>4} mismatch(es)")

        # Export
        report_path = os.path.join(DATA_DIR, "validation_report.csv")
        mismatch_df.to_csv(report_path, index=False)
        print(f"\n  Full report saved → {report_path}")

    print(f"{sep}\n")


# ── Main ──────────────────────────────────────────────────────────────────────

def main(csv_file: str, collection: str, mode: str, fields: list[str]) -> None:
    print(f"\n{'='*65}")
    print("  BULK DATA VALIDATOR — Firebase Firestore")
    print(f"{'='*65}")

    if not os.path.exists(csv_file):
        print(f"\n[ERROR] CSV file not found: {csv_file}")
        print("  Run '1_test_data_generator.py' first to create sample data.\n")
        sys.exit(1)

    df = pd.read_csv(csv_file, dtype=str)
    id_col = next((c for c in df.columns if "id" in c.lower()), df.columns[0])
    print(f"\n  Source CSV : {csv_file}  ({len(df)} records)")
    print(f"  ID column  : {id_col}")
    print(f"  Fields     : {', '.join(fields)}")
    print(f"  Collection : {collection}")

    if mode == "live":
        print("\n[Connecting to Firebase…]")
        db = init_firebase()
        db_records = fetch_firestore_records(db, collection)
    else:
        print("\n[Running in MOCK mode — no Firebase credentials required]")
        db_records = build_mock_firestore(df)

    print("\n[Validating records…]")
    mismatch_df = validate_records(df, db_records, id_col, fields)

    print_report(mismatch_df, len(df), mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bulk-validate CSV records against Firebase Firestore")
    parser.add_argument("--file",       default=os.path.join(DATA_DIR, "users.csv"), help="Source CSV file path")
    parser.add_argument("--collection", default="users",  help="Firestore collection name (default: users)")
    parser.add_argument("--mode",       default="mock",   choices=["mock", "live"], help="'mock' or 'live' (default: mock)")
    parser.add_argument("--fields",     nargs="+",        default=FIELDS_TO_VALIDATE, help="Fields to validate")
    args = parser.parse_args()

    main(args.file, args.collection, args.mode, args.fields)
