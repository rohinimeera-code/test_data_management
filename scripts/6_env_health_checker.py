"""
Script 6: Test Environment Health Checker
==========================================
Performs automated health checks on a test environment and reports
the status of each component. Useful as a pre-test gate or post-
deployment sanity check.

Checks performed
----------------
  1. HTTP endpoint reachability & response time
  2. Firebase / Firestore connectivity (live or mock)
  3. Disk space on the test runner host
  4. CPU & memory utilisation
  5. Required environment variables
  6. Python dependency availability

Usage:
    python 6_env_health_checker.py               # mock mode (no real services needed)
    python 6_env_health_checker.py --mode live   # hit real endpoints + Firebase
    python 6_env_health_checker.py --config ../config/health_config.json
"""

import argparse
import importlib
import json
import os
import platform
import shutil
import sys
import time
from datetime import datetime

CONFIG_DIR     = os.path.join(os.path.dirname(__file__), "..", "config")
DEFAULT_CONFIG = os.path.join(CONFIG_DIR, "health_config.json")

# ── Default configuration ─────────────────────────────────────────────────────

DEFAULT_CFG = {
    "endpoints": [
        {"name": "JSONPlaceholder (public demo)", "url": "https://jsonplaceholder.typicode.com/todos/1", "timeout": 5},
        {"name": "HTTPBin health",                "url": "https://httpbin.org/status/200",               "timeout": 5},
        {"name": "Mock internal API (expected fail)", "url": "http://localhost:8080/api/health",          "timeout": 3},
    ],
    "required_env_vars": [
        "HOME", "PATH",
        "FIREBASE_PROJECT_ID",   # expected in a real env
        "TEST_ENV",              # expected in a real env
    ],
    "required_packages": [
        "pandas", "faker", "openpyxl", "requests", "tabulate", "colorama"
    ],
    "disk_warn_pct":   80,
    "disk_crit_pct":   90,
    "cpu_warn_pct":    75,
    "mem_warn_pct":    80,
}

# ANSI colours
OK   = "\033[92m✓\033[0m"
WARN = "\033[93m⚠\033[0m"
FAIL = "\033[91m✗\033[0m"
INFO = "\033[94mℹ\033[0m"


# ── Individual checks ─────────────────────────────────────────────────────────

def check_endpoint(name: str, url: str, timeout: int, mock: bool) -> dict:
    result = {"check": f"HTTP: {name}", "url": url}
    if mock and "localhost" in url:
        result.update({"status": "SKIP", "detail": "localhost — skipped in mock mode"})
        return result
    try:
        import requests
        t0 = time.time()
        resp = requests.get(url, timeout=timeout)
        elapsed_ms = int((time.time() - t0) * 1000)
        if resp.status_code < 400:
            result.update({"status": "OK", "detail": f"HTTP {resp.status_code} in {elapsed_ms} ms"})
        else:
            result.update({"status": "FAIL", "detail": f"HTTP {resp.status_code} in {elapsed_ms} ms"})
    except Exception as exc:
        if mock:
            result.update({"status": "SKIP", "detail": f"Mock mode — would connect to {url}"})
        else:
            result.update({"status": "FAIL", "detail": str(exc)[:80]})
    return result


def check_firebase(mock: bool) -> dict:
    result = {"check": "Firebase Firestore connectivity", "url": "firestore://"}
    if mock:
        result.update({"status": "MOCK", "detail": "Mock mode — firebase-admin not invoked"})
        return result
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
        sa_path = os.path.join(CONFIG_DIR, "firebase_service_account.json")
        if not os.path.exists(sa_path):
            result.update({"status": "WARN", "detail": "Service-account key not found — skipping live check"})
            return result
        if not firebase_admin._apps:
            cred = credentials.Certificate(sa_path)
            firebase_admin.initialize_app(cred)
        db = firestore.client()
        # Lightweight probe: list collections
        list(db.collections())
        result.update({"status": "OK", "detail": "Firestore reachable"})
    except ImportError:
        result.update({"status": "WARN", "detail": "firebase-admin not installed"})
    except Exception as exc:
        result.update({"status": "FAIL", "detail": str(exc)[:80]})
    return result


def check_disk(warn_pct: int, crit_pct: int) -> dict:
    result = {"check": "Disk space", "url": "local"}
    try:
        total, used, free = shutil.disk_usage("/")
        used_pct = used / total * 100
        free_gb  = free / (1024 ** 3)
        detail   = f"{used_pct:.1f}% used  ({free_gb:.1f} GB free)"
        if used_pct >= crit_pct:
            result.update({"status": "FAIL", "detail": detail})
        elif used_pct >= warn_pct:
            result.update({"status": "WARN", "detail": detail})
        else:
            result.update({"status": "OK", "detail": detail})
    except Exception as exc:
        result.update({"status": "WARN", "detail": str(exc)})
    return result


def check_cpu_memory(cpu_warn: int, mem_warn: int) -> list[dict]:
    results = []
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        results.append({
            "check": "CPU utilisation",
            "url":   "local",
            "status": "WARN" if cpu >= cpu_warn else "OK",
            "detail": f"{cpu:.1f}%",
        })
        results.append({
            "check": "Memory utilisation",
            "url":   "local",
            "status": "WARN" if mem.percent >= mem_warn else "OK",
            "detail": f"{mem.percent:.1f}%  ({mem.available / 1024**3:.1f} GB free)",
        })
    except ImportError:
        results.append({
            "check": "CPU / Memory",
            "url":   "local",
            "status": "SKIP",
            "detail": "psutil not installed — run: pip install psutil",
        })
    return results


def check_env_vars(required: list[str]) -> list[dict]:
    results = []
    for var in required:
        present = var in os.environ
        results.append({
            "check":  f"Env var: {var}",
            "url":    "env",
            "status": "OK" if present else "WARN",
            "detail": "present" if present else "NOT SET",
        })
    return results


def check_packages(packages: list[str]) -> list[dict]:
    results = []
    for pkg in packages:
        try:
            mod = importlib.import_module(pkg)
            ver = getattr(mod, "__version__", "?")
            results.append({"check": f"Package: {pkg}", "url": "python", "status": "OK", "detail": f"v{ver}"})
        except ImportError:
            results.append({"check": f"Package: {pkg}", "url": "python", "status": "FAIL", "detail": "NOT INSTALLED"})
    return results


# ── Runner ────────────────────────────────────────────────────────────────────

def run_checks(cfg: dict, mock: bool) -> list[dict]:
    all_results = []

    # Endpoints
    for ep in cfg.get("endpoints", []):
        all_results.append(check_endpoint(ep["name"], ep["url"], ep.get("timeout", 5), mock))

    # Firebase
    all_results.append(check_firebase(mock))

    # Disk
    all_results.append(check_disk(cfg.get("disk_warn_pct", 80), cfg.get("disk_crit_pct", 90)))

    # CPU / Memory
    all_results.extend(check_cpu_memory(cfg.get("cpu_warn_pct", 75), cfg.get("mem_warn_pct", 80)))

    # Env vars
    all_results.extend(check_env_vars(cfg.get("required_env_vars", [])))

    # Packages
    all_results.extend(check_packages(cfg.get("required_packages", [])))

    return all_results


# ── Report ────────────────────────────────────────────────────────────────────

STATUS_ICON = {
    "OK":   OK,
    "WARN": WARN,
    "FAIL": FAIL,
    "SKIP": INFO,
    "MOCK": INFO,
}


def print_report(results: list[dict], mode: str) -> int:
    sep = "=" * 65
    counts = {"OK": 0, "WARN": 0, "FAIL": 0, "SKIP": 0, "MOCK": 0}

    print(f"\n{sep}")
    print("  TEST ENVIRONMENT HEALTH CHECK")
    print(f"  Mode     : {'LIVE' if mode == 'live' else 'MOCK'}")
    print(f"  Host     : {platform.node()}")
    print(f"  Python   : {platform.python_version()}")
    print(f"  Run time : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(sep)

    prev_group = None
    for r in results:
        # Group headers
        group = r.get("url", "").split("/")[0] if r.get("url") else "other"
        if group != prev_group:
            print(f"\n  {'─'*60}")
            prev_group = group

        icon   = STATUS_ICON.get(r["status"], INFO)
        status = r["status"]
        counts[status] = counts.get(status, 0) + 1
        print(f"  {icon}  [{status:<4}]  {r['check']:<40} {r.get('detail', '')}")

    # Summary
    print(f"\n{sep}")
    print("  SUMMARY")
    print(f"  {'─'*30}")
    total = sum(counts.values())
    for status, icon in [("OK", OK), ("WARN", WARN), ("FAIL", FAIL), ("SKIP", INFO)]:
        print(f"  {icon} {status:<6} : {counts.get(status, 0)}")

    overall = "PASS" if counts.get("FAIL", 0) == 0 else "FAIL"
    colour  = "\033[92m" if overall == "PASS" else "\033[91m"
    print(f"\n  Overall: {colour}{overall}\033[0m")
    print(f"{sep}\n")

    return 0 if overall == "PASS" else 1


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automated test environment health checker")
    parser.add_argument("--mode",   default="mock", choices=["mock", "live"], help="'mock' or 'live' (default: mock)")
    parser.add_argument("--config", default=None, help="Path to JSON config file")
    args = parser.parse_args()

    # Load config
    cfg_path = args.config or DEFAULT_CONFIG
    if os.path.exists(cfg_path):
        with open(cfg_path) as f:
            cfg = json.load(f)
        print(f"  Config loaded from {cfg_path}")
    else:
        cfg = DEFAULT_CFG
        print(f"  Using built-in default configuration.")

    results   = run_checks(cfg, mock=(args.mode == "mock"))
    exit_code = print_report(results, args.mode)
    sys.exit(exit_code)
