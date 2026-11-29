#!/usr/bin/env python3

import socket
import ssl
from collections import defaultdict
import time
import os
import sys
import requests
from pathlib import Path
import logging
from dotenv import load_dotenv

PROBLEMS = ["warn", "findings", "check_errors"]
HOSTS_FILE = Path(__file__).resolve().parent / "hosts.txt"
WARN_DAYS = 30
load_dotenv(Path(__file__).resolve().parent / ".env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def get_days_left(host):
    ctx = ssl.create_default_context()

    with socket.create_connection((host, 443), timeout=5) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert()
            expire = cert["notAfter"]

            expires = ssl.cert_time_to_seconds(expire)
            days_left = (expires - time.time()) / 86400

            return int(days_left)


def check_host(host, warn_days):
    try:
        days = get_days_left(host)
        if days < warn_days:
            return {"host": host, "status": "warn", "details": f"expires in {days} days"}
        else:
            return {"host": host, "status": "ok", "details": f"{days} days"}
    except ssl.SSLCertVerificationError as e:
        return {"host": host, "status": "findings", "details": f"code {e.verify_code}: {e.verify_message}"}
    except socket.gaierror:
        return {"host": host, "status": "check_errors", "details": "DNS lookup failed"}
    except TimeoutError:
        return {"host": host, "status": "check_errors", "details": "timed out"}
    except OSError as e:
        return {"host": host, "status": "check_errors", "details": str(e)}


def send_alert(message):
    url = os.environ["ALERT_WEBHOOK_URL"]

    try:
        resp = requests.post(url, json={"content": message}, timeout=10)
    except requests.RequestException as e:
        logging.error(str(e))
        return False

    if resp.status_code != 204:
        logging.error(f"alert failed: {resp.status_code} {resp.text}")
        return False

    return True


def build_message(results):
    has_problems = any(results[s] for s in PROBLEMS)
    total = sum((len(items) for items in results.values()))

    if not has_problems:
        return f"\u2705 Cert check: {total}/{total} ok"
    else:
        warn = len(results["warn"])
        findings = len(results["findings"])
        check_error = len(results["check_errors"])
        ok = len(results["ok"])

        summary = f"\u26a0\ufe0f Cert check: {warn} warn, {findings} findings, {check_error} check_errors ({ok} ok)"

        lines = [summary]

        for status in PROBLEMS:
            for r in results[status]:
                lines.append(f"{r['host']} - {r['details']}")
        return "\n".join(lines)


def main():
    hosts = []
    messages = defaultdict(list)

    with open(HOSTS_FILE) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            hosts.append(line)

    for host in hosts:
        logging.info(f"checking {host}...")
        res = check_host(host, WARN_DAYS)
        messages[res['status']].append(res)

    msg = build_message(messages)

    print(msg)

    sent = send_alert(msg)
    if sent:
        logging.info("alert sent to discord")
    else:
        logging.info("alert failed to send to discord")

    has_problems = any(messages[s] for s in PROBLEMS)

    return 1 if has_problems or not sent else 0

if __name__ == "__main__":
    sys.exit(main())
