# check_expiry.py
 
Checks the TLS cert on every host in `hosts.txt`, works out how many days each one has left, and posts a report to Discord. If something's broken, it says what and why. If everything's fine, it still posts an all-clear, so a missing message means the check didn't run.
 
## Setup
 
```bash
pip install requests python-dotenv
cp .env.example .env
```
 
Make a webhook in Discord (Server Settings → Integrations → Webhooks → New Webhook), copy the URL, and put it in `.env`:
 
```
ALERT_WEBHOOK_URL=https://discord.com/api/webhooks/...
```
 
That URL is a secret. Anyone who has it can post to your channel, so `.env` is gitignored. Don't commit it, and don't paste it in screenshots.
 
## hosts.txt
 
One host per line. Blank lines and lines starting with `#` get skipped. Every host is checked on port 443.
 
```
# ok
github.com
example.com
 
# findings
expired.badssl.com
```
 
The script finds `hosts.txt` and `.env` next to itself, so you can run it from any directory.
 
## Usage
 
```bash
./check_expiry.py
```
 
`WARN_DAYS` at the top of the script sets the warning threshold (default 30). A valid cert with fewer than that many days left shows up as `warn`.
 
## What the statuses mean
 
| Status | Meaning |
| --- | --- |
| `ok` | Valid cert with at least `WARN_DAYS` left. Counted in the summary, not listed |
| `warn` | Still valid, but fewer than `WARN_DAYS` left. Renew it |
| `finding` | The cert itself is the problem: expired (code 10), hostname mismatch (62), broken chain (20), self-signed (18), untrusted root (19) |
| `check_error` | Couldn't check it at all: DNS lookup failed or the connection timed out |
 
`check_error` is reported on purpose. A host that couldn't be checked should never look like a host that's fine.
 
## Exit codes
 
| Code | Meaning |
| --- | --- |
| 0 | Everything ok and the alert was sent |
| 1 | Found problems, or the Discord alert failed to send |
 
So cron or CI can tell when something's wrong without reading the text.
 
## Output
 
The report goes to stdout and the logs go to stderr, so you can split them:
 
```bash
./check_expiry.py 2>/dev/null   # report only
./check_expiry.py >/dev/null    # logs only
```
 
Example report against the test hosts:
 
```
⚠️ Cert check: 0 warn, 5 findings, 2 check_errors (5 ok)
expired.badssl.com - code 10: certificate has expired
wrong.host.badssl.com - code 62: Hostname mismatch, certificate is not valid for 'wrong.host.badssl.com'.
incomplete-chain.badssl.com - code 20: unable to get local issuer certificate
self-signed.badssl.com - code 18: self-signed certificate
untrusted-root.badssl.com - code 19: self-signed certificate in certificate chain
this-host-does-not-exist.invalid - DNS lookup failed
10.255.255.1 - timed out
```
 
And when everything's healthy:
 
```
✅ Cert check: 5/5 ok
```
 
