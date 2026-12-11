#!/usr/bin/env python3

import argparse
import logging
import sys
from datetime import datetime, timezone

import boto3
from botocore.exceptions import BotoCoreError, ClientError

KEY_TYPES = [
    "RSA_1024", "RSA_2048", "RSA_3072", "RSA_4096",
    "EC_prime256v1", "EC_secp384r1", "EC_secp521r1",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit ACM certificates for expiry, unused certs, weak keys, and renewal eligibility")
    parser.add_argument("--regions", nargs="+", default=["us-east-1"], help="regions to scan (default: us-east-1)")
    parser.add_argument("--days", type=int, default=30, help="flag certs expiring within this many days (default: 30)")

    args = parser.parse_args()

    if args.days < 1:
        parser.error("Days must be positive")

    return args


def check_account(sts) -> None:
    try:
        curr_id = sts.get_caller_identity()
        curr_acc = curr_id["Account"]
    except (ClientError, BotoCoreError) as e:
        logging.error(str(e))
        sys.exit(2)

    logging.info(f"running script as {curr_acc}...")


def get_certs(acm) -> list[dict]:
    certs = []
    paginator = acm.get_paginator("list_certificates")

    for page in paginator.paginate(Includes={"keyTypes": KEY_TYPES}):
        for summary in page["CertificateSummaryList"]:
            arn = summary["CertificateArn"]
            certs.append(acm.describe_certificate(CertificateArn=arn)["Certificate"])

    return certs


def findings(cert: dict, now: datetime, days: int) -> list[str]:
    reasons = []

    if "NotAfter" not in cert:
        reasons.append(f"not issued ({cert['Status']})")
    else:
        days_remaining = (cert["NotAfter"] - now).days
        if days_remaining < 0:
            reasons.append("expired")
        elif days_remaining < days:
            reasons.append(f"expiring in {days_remaining} days")

    if not cert.get("InUseBy"):
        reasons.append("unused")

    if cert["KeyAlgorithm"] == "RSA-1024":
        reasons.append("weak key")

    if cert.get("RenewalEligibility") == "INELIGIBLE":
        reasons.append("not renewal eligible")

    return reasons


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    logging.getLogger("botocore").setLevel(logging.WARNING)

    args = parse_args()
    check_account(boto3.client("sts"))

    now = datetime.now(timezone.utc)
    count = 0
    flagged_cnt = 0
    errors = []

    for region in args.regions:
        try:
            acm = boto3.client("acm", region_name=region)
            certs = get_certs(acm)
        except (ClientError, BotoCoreError) as e:
            errors.append((region, e))
            continue

        for cert in certs:
            if "NotAfter" in cert:
                days_text = f"{(cert['NotAfter'] - now).days} days remaining"
            else:
                days_text = "n/a"
            print(
                f"{region} | {cert['DomainName']} | {cert['Status']} | {cert['Type']} | "
                f"{cert['KeyAlgorithm']} | {days_text} | In use: {len(cert.get('InUseBy', []))}")

            reasons = findings(cert, now, args.days)
            if reasons:
                print(f"  findings: {', '.join(reasons)}")
                flagged_cnt += 1

            count += 1

    logging.info(f"Count: {count}")
    logging.info(f"Flagged Count: {flagged_cnt}")

    if errors:
        for region, error in errors:
            logging.error(f"{region} | {error}")
        sys.exit(2)

    sys.exit(1 if flagged_cnt else 0)


if __name__ == "__main__":
    main()
