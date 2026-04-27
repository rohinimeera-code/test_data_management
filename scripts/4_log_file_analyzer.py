"""
Script 4: Log File Analyzer
=============================
Parses application / test-runner log files, extracts structured events,
and produces a summary report with error counts, timelines, and slow
operations.

Supported log formats
---------------------
* Standard   :  2024-03-15 10:23:45 [ERROR]  Payment service timeout
* Bracketed  :  [2024-03-15T10:23:45] [WARN]  Retry attempt 3
* Plain text :  fallback line-by-line scan

Usage:
    python 4_log_file_analyzer.py                              # generates + parses sample log
    python 4_log_file_analyzer.py --file path/to/app.log
    python 4_log_file_analyzer.py --generate                   # regenerate sample log only
"""

import argparse
import os
import random
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta

LOGS_DIR   = os.path.join(os.path.dirname(__file__), "..", "logs")
SAMPLE_LOG = os.path.join(LOGS_DIR, "sample_app.log")

# Log-level colours (ANSI)
COLOURS = {
    "ERROR":   "\033[91m",
    "WARN":    "\033[93m",
    "WARNING": "\033[93m",
    "INFO":    "\033[94m",
    "DEBUG":   "\033[90m",
    "RESET":   "\033[0m",
}

LOG_PATTERN = re.compile(
    r"(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})"
    r".*?\[(?P<level>DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL)\]"
    r"\s+(?P<message>.+)"
)

SLOW_OP_RE  = re.compile(r"completed in (?P<ms>\d+)ms", re.IGNORECASE)


# ── Sample log generator ──────────────────────────────────────────────────────

MESSAGES = {
    "INFO": [
        "User USR-{n} logged in successfully",
        "Order ORD-{n} created — amount: ${amt}",
        "Search query processed in {ms}ms",
        "Payment gateway responded in {ms}ms",
        "Health check passed for service '{svc}'",
        "Cache hit for key 'session_{n}'",
        "Batch job completed in {ms}ms — processed {n} records",
    ],
    "DEBUG": [
        "DB query completed in {ms}ms — rows returned: {n}",
        "Token refreshed for user USR-{n}",
        "Config reloaded from environment",
        "Connection pool size: {n}",
    ],
    "WARN": [
        "Response time for '{svc}' is high: {ms}ms",
        "Retry attempt {n} for payment USR-{n}",
        "Disk usage at {n}%",
        "Rate limit approaching for API key ending …{n}",
        "Deprecated endpoint /v1/orders called by USR-{n}",
    ],
    "ERROR": [
        "Database connection timeout for query in '{svc}' module",
        "NullPointerException in CheckoutController.java:142",
        "Payment failed for order ORD-{n}: gateway timeout",
        "Authentication token expired — user USR-{n} forced logout",
        "File not found: /tmp/upload_{n}.csv",
        "Service '{svc}' returned HTTP 500",
        "Failed to send notification to USR-{n}: SMTP error",
    ],
}
SERVICES = ["auth", "checkout", "search", "payments", "notifications", "profile", "orders"]


def generate_sample_log(n_lines: int = 400) -> str:
    os.makedirs(LOGS_DIR, exist_ok=True)
    random.seed(77)

    start_time = datetime.now() - timedelta(hours=6)
    lines = []

    for i in range(n_lines):
        ts    = (start_time + timedelta(seconds=i * 54)).strftime("%Y-%m-%d %H:%M:%S")
        level = random.choices(
            ["INFO", "DEBUG", "WARN", "ERROR"],
            weights=[55, 20, 15, 10],
        )[0]
        template = random.choice(MESSAGES[level])
        msg = template.format(
            n   = random.randint(1, 9999),
            amt = round(random.uniform(10, 999), 2),
            ms  = random.randint(12, 8500),
            svc = random.choice(SERVICES),
        )
        lines.append(f"{ts} [{level}]  {msg}")

    with open(SAMPLE_LOG, "w") as f:
        f.write("\n".join(lines))

    return SAMPLE_LOG


# ── Parser ────────────────────────────────────────────────────────────────────

def parse_log(filepath: str) -> list[dict]:
    events = []
    with open(filepath, encoding="utf-8", errors="replace") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            m = LOG_PATTERN.search(line)
            if m:
                ts_str  = m.group("ts").replace("T", " ")
                try:
                    ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    ts = None
                events.append({
                    "line":    lineno,
                    "ts":      ts,
                    "level":   m.group("level").upper(),
                    "message": m.group("message"),
                    "raw":     line,
                })
            else:
                events.append({
                    "line":    lineno,
                    "ts":      None,
                    "level":   "UNKNOWN",
                    "message": line,
                    "raw":     line,
                })
    return events


# ── Analysis ──────────────────────────────────────────────────────────────────

def level_summary(events: list[dict]) -> Counter:
    return Counter(e["level"] for e in events)


def extract_errors(events: list[dict]) -> list[dict]:
    return [e for e in events if e["level"] in ("ERROR", "CRITICAL")]


def extract_slow_ops(events: list[dict], threshold_ms: int = 3000) -> list[dict]:
    slow = []
    for e in events:
        m = SLOW_OP_RE.search(e["message"])
        if m and int(m.group("ms")) >= threshold_ms:
            slow.append({"line": e["line"], "ms": int(m.group("ms")), "message": e["message"]})
    return sorted(slow, key=lambda x: -x["ms"])


def hourly_error_rate(events: list[dict]) -> dict[str, int]:
    hourly: dict[str, int] = defaultdict(int)
    for e in events:
        if e["level"] in ("ERROR", "CRITICAL") and e["ts"]:
            key = e["ts"].strftime("%Y-%m-%d %H:00")
            hourly[key] += 1
    return dict(sorted(hourly.items()))


# ── Report ────────────────────────────────────────────────────────────────────

def _colour(level: str, text: str) -> str:
    return f"{COLOURS.get(level, '')}{text}{COLOURS['RESET']}"


def print_report(events: list[dict], filepath: str, slow_threshold: int) -> None:
    sep = "=" * 65
    counts  = level_summary(events)
    errors  = extract_errors(events)
    slow    = extract_slow_ops(events, slow_threshold)
    hourly  = hourly_error_rate(events)

    print(f"\n{sep}")
    print("  LOG FILE ANALYSIS REPORT")
    print(f"  File     : {filepath}")
    print(f"  Run time : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(sep)

    # Level summary
    print(f"\n{'─'*65}")
    print("  [1] LOG LEVEL SUMMARY")
    print(f"{'─'*65}")
    total = sum(counts.values())
    for level in ["INFO", "DEBUG", "WARN", "WARNING", "ERROR", "CRITICAL", "UNKNOWN"]:
        if level in counts:
            pct = counts[level] / total * 100
            bar = "█" * int(pct / 2)
            print(f"  {_colour(level, f'{level:<10}')}  {counts[level]:>5}  ({pct:5.1f}%)  {bar}")
    print(f"\n  Total lines parsed : {total}")

    # Recent errors
    print(f"\n{'─'*65}")
    print(f"  [2] ERRORS  (last 10 of {len(errors)})")
    print(f"{'─'*65}")
    if not errors:
        print("  ✓ No errors found.")
    else:
        for e in errors[-10:]:
            ts_str = e["ts"].strftime("%H:%M:%S") if e["ts"] else "??:??:??"
            print(f"  {_colour('ERROR', 'ERR')} line {e['line']:>4}  {ts_str}  {e['message'][:70]}")

    # Slow operations
    print(f"\n{'─'*65}")
    print(f"  [3] SLOW OPERATIONS  (>{slow_threshold} ms, top 10)")
    print(f"{'─'*65}")
    if not slow:
        print(f"  ✓ No operations exceeded {slow_threshold} ms.")
    else:
        for s in slow[:10]:
            print(f"  line {s['line']:>4}  {_colour('WARN', str(s['ms']) + ' ms'):<20}  {s['message'][:55]}")

    # Hourly error trend
    if hourly:
        print(f"\n{'─'*65}")
        print("  [4] HOURLY ERROR TREND")
        print(f"{'─'*65}")
        max_val = max(hourly.values()) or 1
        for hour, cnt in list(hourly.items())[-12:]:        # last 12 hours
            bar = "█" * int(cnt / max_val * 30)
            print(f"  {hour}  {cnt:>3}  {_colour('ERROR', bar)}")

    # Export errors to CSV
    if errors:
        import csv
        out_path = os.path.join(LOGS_DIR, "error_report.csv")
        with open(out_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["line", "ts", "level", "message"])
            writer.writeheader()
            for e in errors:
                writer.writerow({"line": e["line"], "ts": e["ts"], "level": e["level"], "message": e["message"]})
        print(f"\n  Error report saved → {out_path}")

    print(f"{sep}\n")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyse application / test log files")
    parser.add_argument("--file",      default=None,  help="Path to log file (generates sample if omitted)")
    parser.add_argument("--generate",  action="store_true", help="Regenerate sample log and exit")
    parser.add_argument("--slow-ms",   type=int, default=3000, help="Slow-op threshold in ms (default: 3000)")
    args = parser.parse_args()

    if args.generate or args.file is None:
        log_path = generate_sample_log()
        print(f"  Sample log generated → {log_path}")
        if args.generate:
            exit(0)
    else:
        log_path = args.file
        if not os.path.exists(log_path):
            print(f"[ERROR] Log file not found: {log_path}")
            exit(1)

    events = parse_log(log_path)
    print_report(events, log_path, args.slow_ms)
