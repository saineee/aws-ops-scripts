#!/usr/bin/env python3

import logging
import boto3
import argparse
from botocore.exceptions import BotoCoreError, ClientError
import sys
from datetime import datetime, timezone


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit ACM certificates for expiry, unused certs, weak keys, and renewal eligibility")
    parser.add_argument("--regions", nargs="+", default=["us-east-1"], help="regions to scan (default: us-east-1)")
    parser.add_argument("--days", type=int, default=30, help="flag certs expiring within this many days (default: 30)")

    args = parser.parse_args()

    if args.days < 1:
        parser.error("Days must be positive")

    return args


logging.basicConfig(level=logging.INFO, format=("%(asctime)s - %(levelname)s - %(message)s"))
logging.getLogger("botocore").setLevel(level=logging.WARNING)

def check_account(sts) -> None:
    try:
        sts = boto3.client("sts")
        curr_id = sts.get_caller_identity()
        curr_acc = curr_id["Account"]
    except (ClientError, BotoCoreError) as e:
        logging.error(str(e))
        sys.exit(2)

    logging.info(f"running script as {curr_acc}...")

count = 0
flagged_cnt = 0
found = False
errors = []

def get_certs(acm) -> list[dict]:
    pass

def findings(cert: dict, now: datetime) -> list[str]:
    pass

for region in args.regions:
    try:
        acm = boto3.client("acm", region_name=region)
        paginator = acm.get_paginator("list_certificates")

        for page in paginator.paginate(Includes={"keyTypes": [
            "RSA_1024", "RSA_2048", "RSA_3072", "RSA_4096",
            "EC_prime256v1", "EC_secp384r1", "EC_secp521r1",
        ]}):
            for summary in page["CertificateSummaryList"]:
                arn = summary["CertificateArn"]
                cert = acm.describe_certificate(CertificateArn=arn)["Certificate"]
                domain = cert["DomainName"]
                status = cert["Status"]
                type = cert["Type"]
                key_algo = cert["KeyAlgorithm"]
                days_remaining = (cert["NotAfter"] - datetime.now(timezone.utc)).days
                in_use_count = len(cert["InUseBy"])
                findings = []

                print(
                    f"{region} | {domain} | {status} | {type} | {key_algo} | {days_remaining} days remaining | In use: {in_use_count}")

                if days_remaining < 0:
                    findings.append("expired")
                elif args.days > days_remaining:
                    findings.append(f"expiring in {days_remaining} days")

                if not in_use_count:
                    findings.append("unused")

                if cert["KeyAlgorithm"] == "RSA-1024":
                    findings.append("weak key")

                if cert["RenewalEligibility"] == "INELIGIBLE":
                    findings.append("not renewal eligible")

                if findings:
                    message = "findings: "
                    message += ", ".join(findings)
                    found = True
                    print(message)

                flagged_cnt += 1
                count += 1

    except (ClientError, BotoCoreError) as e:
        errors.append((region, e))

logging.info(f"Count: {count}")
logging.info(f"Flagged Count: {flagged_cnt}")

if errors:
    for region, error in errors:
        logging.error(f"{region} | {error}")
        sys.exit(2)

sys.exit(1) if found else sys.exit(0)
def main() -> None:
    pass

if __name__ == "__main__":
    sys.exit(main())
