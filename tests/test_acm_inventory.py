from acm.acm_inventory import findings
from datetime import datetime, timedelta, timezone

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def test_findings_expiring_cert():
    cert = {
        "Status": "ISSUED",
        "NotAfter": NOW + timedelta(days=5),
        "InUseBy": ["arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/test/abc"],
        "KeyAlgorithm": "RSA-2048",
        "RenewalEligibility": "ELIGIBLE",
    }

    reasons = findings(cert, NOW, 30)

    assert reasons == ["expiring in 5 days"]

def test_findings_not_issued_cert():
    cert = {
        "Status": "PENDING_VALIDATION",
        "InUseBy": ["arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/test/abc"],
        "KeyAlgorithm": "RSA-2048",
        "RenewalEligibility": "ELIGIBLE",
    }

    reasons = findings(cert, NOW, 30)

    assert reasons == ["not issued (PENDING_VALIDATION)"]
