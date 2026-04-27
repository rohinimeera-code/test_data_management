"""
test_data_manager.py — Python Utility Scripts for Test Data Management
========================================================================
A single entry-point combining all QA test-data utilities.

Subcommands
-----------
  generate   Generate synthetic users, orders, and defect records (CSV + Excel)
  parse      Parse & quality-check any CSV or Excel file
  validate   Bulk-validate CSV records against Firebase Firestore
  logs       Analyse application / test-runner log files
  defects    Identify defect patterns and hot-spots
  health     Run automated test environment health checks

Usage
-----
  python test_data_manager.py generate
  python test_data_manager.py generate --users 200 --orders 500 --defects 120

  python test_data_manager.py parse
  python test_data_manager.py parse --file data/orders.csv
  python test_data_manager.py parse --file data/test_data_combined.xlsx --sheet Orders

  python test_data_manager.py validate               # mock mode (no Firebase needed)
  python test_data_manager.py validate --mode live   # live Firebase

  python test_data_manager.py logs                   # auto-generates a sample log
  python test_data_manager.py logs --file data/app.log --slow-ms 2000

  python test_data_manager.py defects
  python test_data_manager.py defects --file data/defects.csv

  python test_data_manager.py health                 # mock mode
  python test_data_manager.py health --mode live
"""

import argparse
import csv
import importlib
import json
import os
import platform
import random
import re
import shutil
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta

# Optional heavy imports — loaded only when needed
# pandas, faker, requests, firebase_admin, tabulate

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_DIR   = os.path.join(BASE_DIR, "data")
LOGS_DIR   = os.path.join(BASE_DIR, "logs")
CONFIG_DIR = os.path.join(BASE_DIR, "config")

# ── ANSI helpers ──────────────────────────────────────────────────────────────
RED    = "\033[91m"
YELLOW = "\033[93m"
BLUE   = "\033[94m"
GREEN  = "\033[92m"
GREY   = "\033[90m"
RESET  = "\033[0m"

def _c(colour: str, text: str) -> str:
    return f"{colour}{text}{RESET}"

OK_   = _c(GREEN,  "✓")
WARN_ = _c(YELLOW, "⚠")
FAIL_ = _c(RED,    "✗")
INFO_ = _c(BLUE,   "ℹ")


# ══════════════════════════════════════════════════════════════════════════════
# 1. GENERATE
# ══════════════════════════════════════════════════════════════════════════════

STATUSES        = ["active", "inactive", "pending", "suspended"]
ORDER_STATUS    = ["placed", "processing", "shipped", "delivered", "cancelled", "returned"]
CATEGORIES      = ["Electronics", "Clothing", "Books", "Home & Garden", "Sports", "Toys"]
DEFECT_SEVERITY = ["Critical", "High", "Medium", "Low"]
MODULES         = ["Login", "Checkout", "Search", "Profile", "Payments", "Notifications"]


def _generate_users(fake, n: int) -> list:
    users = []
    for i in range(1, n + 1):
        users.append({
            "user_id":     f"USR-{i:05d}",
            "name":        fake.name(),
            "email":       fake.email(),
            "phone":       fake.phone_number(),
            "dob":         fake.date_of_birth(minimum_age=18, maximum_age=70).strftime("%Y-%m-%d"),
            "address":     fake.address().replace("\n", ", "),
            "city":        fake.city(),
            "country":     fake.country_code(),
            "status":      random.choice(STATUSES),
            "signup_date": fake.date_between(start_date="-5y", end_date="today").strftime("%Y-%m-%d"),
            "last_login":  fake.date_between(start_date="-1y", end_date="today").strftime("%Y-%m-%d"),
        })
    return users


def _generate_orders(fake, n: int, user_ids: list) -> list:
    orders = []
    for i in range(1, n + 1):
        order_date = fake.date_between(start_date="-2y", end_date="today")
        qty = random.randint(1, 10)
        price = round(random.uniform(5.0, 500.0), 2)
        orders.append({
            "order_id":     f"ORD-{i:06d}",
            "user_id":      random.choice(user_ids),
            "product_name": fake.catch_phrase(),
            "category":     random.choice(CATEGORIES),
            "quantity":     qty,
            "unit_price":   price,
            "total_amount": round(qty * price, 2),
            "status":       random.choice(ORDER_STATUS),
            "order_date":   order_date.strftime("%Y-%m-%d"),
            "delivery_date":(order_date + timedelta(days=random.randint(1, 14))).strftime("%Y-%m-%d"),
        })
    return orders


def _generate_defects(fake, n: int) -> list:
    defects = []
    for i in range(1, n + 1):
        found = fake.date_between(start_date="-1y", end_date="today")
        resolved = random.choice([True, True, False])
        defects.append({
            "defect_id":     f"BUG-{i:04d}",
            "title":         fake.sentence(nb_words=6).rstrip("."),
            "module":        random.choice(MODULES),
            "severity":      random.choice(DEFECT_SEVERITY),
            "reported_by":   fake.name(),
            "assigned_to":   fake.name(),
            "found_date":    found.strftime("%Y-%m-%d"),
            "resolved_date": (found + timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d") if resolved else "",
            "status":        "Closed" if resolved else random.choice(["Open", "In Progress", "Reopened"]),
            "environment":   random.choice(["QA", "Staging", "UAT", "Production"]),
        })
    return defects


def _write_csv(records: list, filename: str) -> str:
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    return path


def cmd_generate(args):
    try:
        from faker import Faker
        import pandas as pd
    except ImportError as e:
        sys.exit(f"[ERROR] Missing package: {e}. Run: pip install -r requirements.txt")

    fake = Faker()
    Faker.seed(42)
    random.seed(42)

    print(f"\n{'='*55}\n  GENERATE TEST DATA\n{'='*55}")

    print(f"\n[1/3] Generating {args.users} users …")
    users = _generate_users(fake, args.users)
    print(f"      {OK_} Saved → {_write_csv(users, 'users.csv')}")

    print(f"[2/3] Generating {args.orders} orders …")
    orders = _generate_orders(fake, args.orders, [u["user_id"] for u in users])
    print(f"      {OK_} Saved → {_write_csv(orders, 'orders.csv')}")

    print(f"[3/3] Generating {args.defects} defect records …")
    defects = _generate_defects(fake, args.defects)
    print(f"      {OK_} Saved → {_write_csv(defects, 'defects.csv')}")

    # Combined Excel workbook
    xl_path = os.path.join(DATA_DIR, "test_data_combined.xlsx")
    with pd.ExcelWriter(xl_path, engine="openpyxl") as writer:
        pd.DataFrame(users).to_excel(writer,   sheet_name="Users",   index=False)
        pd.DataFrame(orders).to_excel(writer,  sheet_name="Orders",  index=False)
        pd.DataFrame(defects).to_excel(writer, sheet_name="Defects", index=False)
    print(f"\n[+]   Combined Excel → {xl_path}")

    print(f"\n{'='*55}")
    print(f"  Users {args.users:>5} | Orders {args.orders:>5} | Defects {args.defects:>5}")
    print(f"{'='*55}\n")


# ══════════════════════════════════════════════════════════════════════════════
# 2. PARSE
# ══════════════════════════════════════════════════════════════════════════════

EMAIL_RE = re.compile(r"^[\w.\-+]+@[\w\-]+\.[a-z]{2,}$", re.IGNORECASE)


def cmd_parse(args):
    try:
        import pandas as pd
        from tabulate import tabulate
    except ImportError as e:
        sys.exit(f"[ERROR] Missing package: {e}. Run: pip install -r requirements.txt")

    filepath = args.file or os.path.join(DATA_DIR, "users.csv")
    if not os.path.exists(filepath):
        sys.exit(f"[ERROR] File not found: {filepath}\n  Run: python test_data_manager.py generate")

    ext = os.path.splitext(filepath)[1].lower()
    df  = pd.read_csv(filepath, dtype=str) if ext == ".csv" else \
          pd.read_excel(filepath, sheet_name=args.sheet or 0, dtype=str)

    print(f"\n{'='*60}\n  CSV / EXCEL PARSER & QUALITY REPORT\n{'='*60}")
    print(f"  File  : {filepath}  |  Shape: {df.shape[0]} rows × {df.shape[1]} cols")

    # 1. Nulls
    null_counts = df.isnull().sum() + (df == "").sum()
    null_df = null_counts[null_counts > 0].reset_index()
    null_df.columns = ["column", "null_count"]
    null_df["null_pct"] = (null_df["null_count"] / len(df) * 100).round(2)
    print(f"\n{'─'*60}\n  [1] MISSING VALUES")
    print("  None found." if null_df.empty else tabulate(null_df, headers="keys", tablefmt="rounded_outline", showindex=False))

    # 2. Duplicates
    full_dupes = df.duplicated().sum()
    id_col = next((c for c in df.columns if "id" in c.lower()), None)
    id_dupes = df[id_col].duplicated().sum() if id_col else 0
    print(f"\n{'─'*60}\n  [2] DUPLICATES")
    print(f"  Full-row : {full_dupes}   |   ID ({id_col}) : {id_dupes}")

    # 3. Email
    if "email" in df.columns:
        bad_emails = df["email"].dropna().apply(lambda x: not bool(EMAIL_RE.match(str(x).strip()))).sum()
        print(f"\n{'─'*60}\n  [3] EMAIL VALIDATION")
        print(f"  {OK_} All valid." if bad_emails == 0 else f"  {FAIL_} {bad_emails} invalid email(s).")

    # 4. Dates
    date_cols = [c for c in df.columns if "date" in c.lower()]
    if date_cols:
        print(f"\n{'─'*60}\n  [4] DATE VALIDATION  (YYYY-MM-DD)")
        for col in date_cols:
            bad = df[col].dropna().apply(
                lambda v: not bool(re.match(r"\d{4}-\d{2}-\d{2}", str(v).strip()))
            ).sum()
            icon = OK_ if bad == 0 else FAIL_
            print(f"  {icon}  {col:<25} {bad} invalid")

    # 5. Numeric stats
    num_cols = []
    for c in df.columns:
        try:
            pd.to_numeric(df[c])
            num_cols.append(c)
        except (ValueError, TypeError):
            pass
    if num_cols:
        num_summary = df[num_cols].apply(pd.to_numeric, errors="coerce").describe().T.round(2)
        print(f"\n{'─'*60}\n  [5] NUMERIC STATS")
        print(tabulate(num_summary, headers="keys", tablefmt="rounded_outline", floatfmt=".2f"))

    # 6. Categorical distribution
    print(f"\n{'─'*60}\n  [6] CATEGORICAL DISTRIBUTIONS")
    shown = 0
    for col in df.columns:
        n = df[col].nunique()
        if 1 < n <= 10:
            vc = df[col].value_counts()
            print(f"\n  ▸ {col}")
            for val, cnt in vc.items():
                bar = "█" * int(cnt / vc.max() * 20)
                print(f"    {str(val):<20} {cnt:>5}  {bar}")
            shown += 1
    if shown == 0:
        print("  No low-cardinality columns found.")

    # Export cleaned
    out = os.path.join(DATA_DIR, os.path.splitext(os.path.basename(filepath))[0] + "_cleaned.csv")
    df.dropna(how="all").drop_duplicates().to_csv(out, index=False)
    print(f"\n{'─'*60}\n  Cleaned file → {out}\n{'='*60}\n")


# ══════════════════════════════════════════════════════════════════════════════
# 3. VALIDATE (Firebase)
# ══════════════════════════════════════════════════════════════════════════════

VALIDATE_FIELDS = ["name", "email", "status", "country"]


def _build_mock_db(df, id_col: str) -> dict:
    random.seed(99)
    mock = {}
    for _, row in df.iterrows():
        doc_id = str(row.get(id_col, ""))
        rec = row.to_dict()
        mock[doc_id] = dict(rec)
        if random.random() < 0.15:
            field = random.choice(VALIDATE_FIELDS)
            if field == "status":
                mock[doc_id][field] = random.choice(STATUSES)
            elif field == "country":
                mock[doc_id][field] = random.choice(["US", "GB", "IN", "DE", "FR"])
            elif field == "email":
                mock[doc_id][field] = mock[doc_id][field].replace("@", "_old@")
            else:
                mock[doc_id][field] = str(mock[doc_id][field]) + " [stale]"
    return mock


def cmd_validate(args):
    try:
        import pandas as pd
        from tabulate import tabulate
    except ImportError as e:
        sys.exit(f"[ERROR] Missing package: {e}. Run: pip install -r requirements.txt")

    filepath = args.file or os.path.join(DATA_DIR, "users.csv")
    if not os.path.exists(filepath):
        sys.exit(f"[ERROR] File not found: {filepath}\n  Run: python test_data_manager.py generate")

    df     = pd.read_csv(filepath, dtype=str)
    id_col = next((c for c in df.columns if "id" in c.lower()), df.columns[0])
    fields = args.fields or VALIDATE_FIELDS

    print(f"\n{'='*65}\n  BULK DATA VALIDATOR — Firebase Firestore\n{'='*65}")
    print(f"  Source : {filepath}  ({len(df)} records)")
    print(f"  Mode   : {'🔴 LIVE' if args.mode == 'live' else '🟡 MOCK'}")

    if args.mode == "live":
        try:
            import firebase_admin
            from firebase_admin import credentials, firestore
            sa_path = os.path.join(CONFIG_DIR, "firebase_service_account.json")
            if not os.path.exists(sa_path):
                sys.exit("[ERROR] Service-account key not found at config/firebase_service_account.json")
            if not firebase_admin._apps:
                firebase_admin.initialize_app(credentials.Certificate(sa_path))
            db      = firestore.client()
            db_docs = {doc.id: doc.to_dict() for doc in db.collection(args.collection).stream()}
            print(f"  {OK_} Fetched {len(db_docs)} Firestore documents.")
        except ImportError:
            sys.exit("[ERROR] firebase-admin not installed.")
    else:
        db_docs = _build_mock_db(df, id_col)
        print(f"  {INFO_} Mock DB built with deliberate mismatches.")

    # Compare
    mismatches = []
    for _, row in df.iterrows():
        rid    = str(row.get(id_col, ""))
        db_doc = db_docs.get(rid)
        if db_doc is None:
            mismatches.append({"record_id": rid, "field": "—", "csv_value": "—",
                                "db_value": "NOT IN DB", "issue": "missing_in_db"})
            continue
        for field in fields:
            cv = str(row.get(field, "")).strip()
            dv = str(db_doc.get(field, "")).strip()
            if cv != dv:
                mismatches.append({"record_id": rid, "field": field,
                                   "csv_value": cv, "db_value": dv, "issue": "value_mismatch"})

    import pandas as pd
    mm_df = pd.DataFrame(mismatches)
    bad   = mm_df["record_id"].nunique() if not mm_df.empty else 0

    print(f"\n  Total checked : {len(df)}")
    print(f"  {OK_} Matched    : {len(df) - bad}")
    print(f"  {FAIL_ if bad else OK_} With issues : {bad}")

    if not mm_df.empty:
        print(f"\n{'─'*65}\n  MISMATCH DETAILS (first 30)")
        print(tabulate(mm_df.head(30), headers="keys", tablefmt="rounded_outline", showindex=False))
        print(f"\n  By field:")
        for field, cnt in mm_df["field"].value_counts().items():
            print(f"    {field:<25} {cnt}")
        rpt = os.path.join(DATA_DIR, "validation_report.csv")
        mm_df.to_csv(rpt, index=False)
        print(f"\n  Full report → {rpt}")

    print(f"{'='*65}\n")


# ══════════════════════════════════════════════════════════════════════════════
# 4. LOGS
# ══════════════════════════════════════════════════════════════════════════════

LOG_PATTERN = re.compile(
    r"(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})"
    r".*?\[(?P<level>DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL)\]"
    r"\s+(?P<message>.+)"
)
SLOW_RE = re.compile(r"completed in (?P<ms>\d+)ms", re.IGNORECASE)

_LOG_MSGS = {
    "INFO":  ["User USR-{n} logged in", "Order ORD-{n} created — ${amt}",
              "Search processed in {ms}ms", "Batch completed in {ms}ms — {n} records"],
    "DEBUG": ["DB query in {ms}ms — {n} rows", "Token refreshed for USR-{n}"],
    "WARN":  ["High response time for '{svc}': {ms}ms", "Retry {n} for payment",
              "Disk usage at {n}%", "Deprecated endpoint called by USR-{n}"],
    "ERROR": ["DB timeout in '{svc}' module", "NullPointerException in CheckoutController:142",
              "Payment failed ORD-{n}: gateway timeout", "Service '{svc}' returned HTTP 500",
              "Auth token expired — USR-{n} forced logout"],
}
_SVCS = ["auth", "checkout", "search", "payments", "notifications", "orders"]


def _gen_sample_log(n: int = 400) -> str:
    os.makedirs(LOGS_DIR, exist_ok=True)
    random.seed(77)
    start = datetime.now() - timedelta(hours=6)
    lines = []
    for i in range(n):
        ts    = (start + timedelta(seconds=i * 54)).strftime("%Y-%m-%d %H:%M:%S")
        level = random.choices(["INFO","DEBUG","WARN","ERROR"], weights=[55,20,15,10])[0]
        msg   = random.choice(_LOG_MSGS[level]).format(
            n=random.randint(1, 9999), amt=round(random.uniform(10, 999), 2),
            ms=random.randint(12, 8500), svc=random.choice(_SVCS))
        lines.append(f"{ts} [{level}]  {msg}")
    path = os.path.join(LOGS_DIR, "sample_app.log")
    with open(path, "w") as f:
        f.write("\n".join(lines))
    return path


def cmd_logs(args):
    log_path = args.file
    if not log_path:
        log_path = os.path.join(LOGS_DIR, "sample_app.log")
        if not os.path.exists(log_path):
            print(f"  {INFO_} No log file found — generating sample log …")
            log_path = _gen_sample_log()
            print(f"  {OK_} Sample log → {log_path}")

    if not os.path.exists(log_path):
        sys.exit(f"[ERROR] Log file not found: {log_path}")

    events = []
    with open(log_path, encoding="utf-8", errors="replace") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            m = LOG_PATTERN.search(line)
            if m:
                try:
                    ts = datetime.strptime(m.group("ts").replace("T"," "), "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    ts = None
                events.append({"line": lineno, "ts": ts,
                                "level": m.group("level").upper(), "message": m.group("message")})
            else:
                events.append({"line": lineno, "ts": None, "level": "UNKNOWN", "message": line})

    counts  = Counter(e["level"] for e in events)
    errors  = [e for e in events if e["level"] in ("ERROR","CRITICAL")]
    slow_ms = args.slow_ms
    slow    = sorted(
        [{"line": e["line"], "ms": int(m.group("ms")), "message": e["message"]}
         for e in events if (m := SLOW_RE.search(e["message"])) and int(m.group("ms")) >= slow_ms],
        key=lambda x: -x["ms"]
    )
    hourly: dict = defaultdict(int)
    for e in events:
        if e["level"] in ("ERROR","CRITICAL") and e["ts"]:
            hourly[e["ts"].strftime("%Y-%m-%d %H:00")] += 1

    _lc = {
        "ERROR":"\033[91m","WARN":"\033[93m","WARNING":"\033[93m",
        "INFO":"\033[94m","DEBUG":"\033[90m","RESET":"\033[0m"
    }
    def lc(lvl, txt):
        return f"{_lc.get(lvl,'')}{txt}{_lc['RESET']}"

    print(f"\n{'='*65}\n  LOG FILE ANALYSIS REPORT\n  File: {log_path}\n{'='*65}")

    print(f"\n{'─'*65}\n  [1] LEVEL SUMMARY")
    total = sum(counts.values())
    for lvl in ["INFO","DEBUG","WARN","WARNING","ERROR","CRITICAL","UNKNOWN"]:
        if lvl in counts:
            pct = counts[lvl] / total * 100
            print(f"  {lc(lvl, f'{lvl:<10}')}  {counts[lvl]:>5}  ({pct:5.1f}%)  {'█'*int(pct/2)}")
    print(f"  Total : {total}")

    print(f"\n{'─'*65}\n  [2] RECENT ERRORS (last 10 of {len(errors)})")
    if not errors:
        print(f"  {OK_} No errors.")
    else:
        for e in errors[-10:]:
            ts = e["ts"].strftime("%H:%M:%S") if e["ts"] else "??:??:??"
            print(f"  {lc('ERROR','ERR')} line {e['line']:>4}  {ts}  {e['message'][:70]}")

    print(f"\n{'─'*65}\n  [3] SLOW OPERATIONS  (>{slow_ms} ms, top 10)")
    if not slow:
        print(f"  {OK_} None exceeded {slow_ms} ms.")
    else:
        for s in slow[:10]:
            print(f"  line {s['line']:>4}  {lc('WARN', str(s['ms'])+' ms'):<20}  {s['message'][:55]}")

    if hourly:
        print(f"\n{'─'*65}\n  [4] HOURLY ERROR TREND (last 12 h)")
        items = sorted(hourly.items())[-12:]
        max_v = max(v for _, v in items) or 1
        for hour, cnt in items:
            bar = "█" * int(cnt / max_v * 30)
            print(f"  {hour}  {cnt:>3}  {lc('ERROR', bar)}")

    if errors:
        rpt = os.path.join(LOGS_DIR, "error_report.csv")
        with open(rpt, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["line","ts","level","message"])
            w.writeheader()
            for e in errors:
                w.writerow({"line":e["line"],"ts":e["ts"],"level":e["level"],"message":e["message"]})
        print(f"\n  Error report → {rpt}")

    print(f"{'='*65}\n")


# ══════════════════════════════════════════════════════════════════════════════
# 5. DEFECTS
# ══════════════════════════════════════════════════════════════════════════════

SEV_ORDER = ["Critical", "High", "Medium", "Low"]
BAR_W     = 30


def _bar(val, max_val, w=BAR_W):
    return "█" * int(val / max_val * w) + "░" * (w - int(val / max_val * w)) if max_val else ""


def cmd_defects(args):
    try:
        import pandas as pd
    except ImportError as e:
        sys.exit(f"[ERROR] Missing package: {e}. Run: pip install -r requirements.txt")

    filepath = args.file or os.path.join(DATA_DIR, "defects.csv")
    if not os.path.exists(filepath):
        sys.exit(f"[ERROR] File not found: {filepath}\n  Run: python test_data_manager.py generate")

    df = pd.read_csv(filepath, dtype=str)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    for col in ["found_date", "resolved_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    print(f"\n{'='*65}\n  DEFECT PATTERN ANALYSIS  ({len(df)} records)\n{'='*65}")

    # Module density
    if "module" in df.columns:
        mod = df["module"].value_counts().reset_index()
        mod.columns = ["module","count"]
        if "severity" in df.columns:
            crit = df[df["severity"]=="Critical"].groupby("module").size()
            mod["critical"] = mod["module"].map(crit).fillna(0).astype(int)
        print(f"\n{'─'*65}\n  [1] DEFECTS BY MODULE")
        mx = mod["count"].max()
        for _, r in mod.iterrows():
            tag = f"  {_c(RED, str(r.get('critical',0))+' crit')}" if r.get("critical",0) > 0 else ""
            print(f"  {r['module']:<22} {r['count']:>3}  {_bar(r['count'], mx)}{tag}")

    # Severity
    if "severity" in df.columns:
        sv  = {s: int(df["severity"].value_counts().get(s, 0)) for s in SEV_ORDER}
        mx  = max(sv.values()) or 1
        svc = {"Critical":RED,"High":YELLOW,"Medium":BLUE,"Low":GREEN}
        print(f"\n{'─'*65}\n  [2] SEVERITY DISTRIBUTION")
        for s in SEV_ORDER:
            print(f"  {_c(svc[s], f'{s:<12}')}  {sv[s]:>4}  {_c(svc[s], _bar(sv[s], mx))}")

    # Resolution time
    if {"found_date","resolved_date","severity"}.issubset(df.columns):
        res = df.dropna(subset=["found_date","resolved_date"]).copy()
        res["days"] = (res["resolved_date"] - res["found_date"]).dt.days
        res = res[res["days"] >= 0]
        if not res.empty:
            stats = res.groupby("severity")["days"].agg(count="count", mean="mean",
                                                         median="median", max="max").round(1)
            print(f"\n{'─'*65}\n  [3] RESOLUTION TIME (days)")
            print(f"  {'Severity':<12} {'Count':>6} {'Mean':>8} {'Median':>8} {'Max':>6}")
            print(f"  {'─'*46}")
            for sev in SEV_ORDER:
                if sev in stats.index:
                    r = stats.loc[sev]
                    print(f"  {sev:<12} {int(r['count']):>6} {r['mean']:>8.1f} {r['median']:>8.1f} {int(r['max']):>6}")

    # Weekly trend
    if "found_date" in df.columns:
        trend = df.dropna(subset=["found_date"]).copy()
        trend["week"] = trend["found_date"].dt.to_period("W").astype(str)
        wt = trend.groupby("week").size().tail(12)
        if not wt.empty:
            mx = wt.max()
            print(f"\n{'─'*65}\n  [4] WEEKLY TREND (last 12 weeks)")
            for week, cnt in wt.items():
                print(f"  {week}  {cnt:>3}  {_bar(cnt, mx, 20)}")

    # Open vs Closed
    if "status" in df.columns:
        def _bucket(s):
            return "Closed" if any(x in str(s).lower() for x in ["close","resolve","fix"]) else "Open"
        ov = df["status"].map(_bucket).value_counts().to_dict()
        total = sum(ov.values()) or 1
        print(f"\n{'─'*65}\n  [5] OPEN vs CLOSED")
        for k, v in ov.items():
            print(f"  {k:<10} {v:>4}  ({v/total*100:5.1f}%)  {_bar(v, total)}")

    # Top assignees
    if {"assigned_to","status"}.issubset(df.columns):
        open_df = df[~df["status"].str.lower().isin(["closed","resolved","fixed"])]
        top = open_df["assigned_to"].value_counts().head(5)
        if not top.empty:
            mx = top.max()
            print(f"\n{'─'*65}\n  [6] TOP ASSIGNEES — OPEN DEFECTS")
            for name, cnt in top.items():
                print(f"  {str(name):<30} {cnt:>3}  {_bar(cnt, mx, 20)}")

    # Export
    if "module" in df.columns:
        rpt = os.path.join(DATA_DIR, "defect_pattern_summary.csv")
        df["module"].value_counts().reset_index().to_csv(rpt, index=False)
        print(f"\n  Summary exported → {rpt}")

    print(f"{'='*65}\n")


# ══════════════════════════════════════════════════════════════════════════════
# 6. HEALTH
# ══════════════════════════════════════════════════════════════════════════════

DEFAULT_HEALTH_CFG = {
    "endpoints": [
        {"name": "JSONPlaceholder (public demo)", "url": "https://jsonplaceholder.typicode.com/todos/1", "timeout": 5},
        {"name": "HTTPBin health",                "url": "https://httpbin.org/status/200",               "timeout": 5},
        {"name": "Internal API (localhost)",       "url": "http://localhost:8080/api/health",             "timeout": 3},
    ],
    "required_env_vars":  ["HOME", "PATH", "FIREBASE_PROJECT_ID", "TEST_ENV"],
    "required_packages":  ["pandas", "faker", "openpyxl", "requests", "tabulate", "colorama"],
    "disk_warn_pct": 80, "disk_crit_pct": 90,
    "cpu_warn_pct":  75, "mem_warn_pct":  80,
}

S_ICON = {"OK": OK_, "WARN": WARN_, "FAIL": FAIL_, "SKIP": INFO_, "MOCK": INFO_}


def _check_endpoint(name, url, timeout, mock):
    r = {"check": f"HTTP: {name}", "url": url}
    if mock and "localhost" in url:
        return {**r, "status":"SKIP", "detail":"localhost — skipped in mock mode"}
    try:
        import requests
        t0   = time.time()
        resp = requests.get(url, timeout=timeout)
        ms   = int((time.time()-t0)*1000)
        status = "OK" if resp.status_code < 400 else "FAIL"
        return {**r, "status": status, "detail": f"HTTP {resp.status_code} in {ms} ms"}
    except Exception as exc:
        if mock:
            return {**r, "status":"SKIP", "detail":f"Mock — would connect to {url}"}
        return {**r, "status":"FAIL", "detail": str(exc)[:80]}


def cmd_health(args):
    cfg_path = args.config or os.path.join(CONFIG_DIR, "health_config.json")
    cfg = json.load(open(cfg_path)) if os.path.exists(cfg_path) else DEFAULT_HEALTH_CFG
    mock = (args.mode == "mock")

    results = []

    for ep in cfg.get("endpoints", []):
        results.append(_check_endpoint(ep["name"], ep["url"], ep.get("timeout",5), mock))

    # Firebase
    fb = {"check":"Firebase Firestore", "url":"firestore://"}
    if mock:
        fb.update({"status":"MOCK", "detail":"Mock mode — not invoked"})
    else:
        try:
            import firebase_admin
            from firebase_admin import credentials, firestore
            sa = os.path.join(CONFIG_DIR, "firebase_service_account.json")
            if not os.path.exists(sa):
                fb.update({"status":"WARN","detail":"Service-account key not found"})
            else:
                if not firebase_admin._apps:
                    firebase_admin.initialize_app(credentials.Certificate(sa))
                list(firestore.client().collections())
                fb.update({"status":"OK","detail":"Firestore reachable"})
        except ImportError:
            fb.update({"status":"WARN","detail":"firebase-admin not installed"})
        except Exception as exc:
            fb.update({"status":"FAIL","detail":str(exc)[:80]})
    results.append(fb)

    # Disk
    try:
        total, used, free = shutil.disk_usage("/")
        pct   = used/total*100
        detail= f"{pct:.1f}% used  ({free/1024**3:.1f} GB free)"
        status= "FAIL" if pct >= cfg.get("disk_crit_pct",90) else "WARN" if pct >= cfg.get("disk_warn_pct",80) else "OK"
        results.append({"check":"Disk space","url":"local","status":status,"detail":detail})
    except Exception as e:
        results.append({"check":"Disk space","url":"local","status":"WARN","detail":str(e)})

    # CPU / Memory
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        results.append({"check":"CPU","url":"local",
                         "status":"WARN" if cpu>=cfg.get("cpu_warn_pct",75) else "OK","detail":f"{cpu:.1f}%"})
        results.append({"check":"Memory","url":"local",
                         "status":"WARN" if mem.percent>=cfg.get("mem_warn_pct",80) else "OK",
                         "detail":f"{mem.percent:.1f}%  ({mem.available/1024**3:.1f} GB free)"})
    except ImportError:
        results.append({"check":"CPU/Memory","url":"local","status":"SKIP","detail":"pip install psutil"})

    # Env vars
    for var in cfg.get("required_env_vars",[]):
        results.append({"check":f"Env: {var}","url":"env",
                         "status":"OK" if var in os.environ else "WARN",
                         "detail":"present" if var in os.environ else "NOT SET"})

    # Packages
    for pkg in cfg.get("required_packages",[]):
        try:
            mod = importlib.import_module(pkg)
            results.append({"check":f"Package: {pkg}","url":"python","status":"OK",
                             "detail":f"v{getattr(mod,'__version__','?')}"})
        except ImportError:
            results.append({"check":f"Package: {pkg}","url":"python","status":"FAIL","detail":"NOT INSTALLED"})

    # Print
    counts = Counter(r["status"] for r in results)
    print(f"\n{'='*65}\n  TEST ENVIRONMENT HEALTH CHECK")
    print(f"  Mode   : {'LIVE' if not mock else 'MOCK'}  |  Host: {platform.node()}  |  Python: {platform.python_version()}")
    print(f"  Time   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n{'='*65}")

    prev_url = None
    for r in results:
        grp = (r.get("url","") or "").split("/")[0]
        if grp != prev_url:
            print(f"\n  {'─'*60}")
            prev_url = grp
        icon = S_ICON.get(r["status"], INFO_)
        print(f"  {icon}  [{r['status']:<4}]  {r['check']:<38} {r.get('detail','')}")

    overall = "PASS" if counts.get("FAIL",0) == 0 else "FAIL"
    colour  = GREEN if overall == "PASS" else RED
    print(f"\n{'─'*65}")
    for s, ic in [("OK",OK_),("WARN",WARN_),("FAIL",FAIL_),("SKIP",INFO_)]:
        print(f"  {ic} {s:<6}: {counts.get(s,0)}")
    print(f"\n  Overall: {_c(colour, overall)}\n{'='*65}\n")

    return 0 if overall == "PASS" else 1


# ══════════════════════════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        prog="test_data_manager.py",
        description="Python Utility Scripts for Test Data Management",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_data_manager.py generate
  python test_data_manager.py parse --file data/orders.csv
  python test_data_manager.py validate
  python test_data_manager.py logs
  python test_data_manager.py defects
  python test_data_manager.py health
        """
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    # generate
    p = sub.add_parser("generate", help="Generate synthetic users, orders, and defect records")
    p.add_argument("--users",   type=int, default=100)
    p.add_argument("--orders",  type=int, default=300)
    p.add_argument("--defects", type=int, default=80)

    # parse
    p = sub.add_parser("parse", help="Parse & quality-check a CSV or Excel file")
    p.add_argument("--file",  default=None, help="Path to CSV or Excel (default: data/users.csv)")
    p.add_argument("--sheet", default=None, help="Sheet name (Excel only)")

    # validate
    p = sub.add_parser("validate", help="Bulk-validate CSV records against Firebase Firestore")
    p.add_argument("--file",       default=None,   help="Source CSV (default: data/users.csv)")
    p.add_argument("--collection", default="users",help="Firestore collection name")
    p.add_argument("--mode",       default="mock", choices=["mock","live"])
    p.add_argument("--fields",     nargs="+",      default=None)

    # logs
    p = sub.add_parser("logs", help="Analyse application / test-runner log files")
    p.add_argument("--file",    default=None, help="Log file path (auto-generates sample if omitted)")
    p.add_argument("--slow-ms", type=int, default=3000, dest="slow_ms")

    # defects
    p = sub.add_parser("defects", help="Identify defect patterns and hot-spots")
    p.add_argument("--file", default=None, help="Defect CSV path (default: data/defects.csv)")

    # health
    p = sub.add_parser("health", help="Run automated test environment health checks")
    p.add_argument("--mode",   default="mock", choices=["mock","live"])
    p.add_argument("--config", default=None,  help="Path to JSON config file")

    args = parser.parse_args()
    dispatch = {
        "generate": cmd_generate,
        "parse":    cmd_parse,
        "validate": cmd_validate,
        "logs":     cmd_logs,
        "defects":  cmd_defects,
        "health":   cmd_health,
    }
    sys.exit(dispatch[args.command](args) or 0)


if __name__ == "__main__":
    main()
