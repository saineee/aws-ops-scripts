# custodian
 
Cloud Custodian versions of the same kind of guardrails as the Python scripts. Each
policy is a YAML file: a **filter** for what's non-compliant, and an optional
**action** for what to do about it. Most of these are report-only.
 
| File | Policy | What it finds | What it does |
|------|--------|---------------|--------------|
| `ec2/stop-unowned.yml` | `ec2-stop-unowned` | Running instances with a missing or blank `Owner` tag | Reports only (Custodian port of `ec2/stop_unowned.py`) |
| `ec2/ec2-unowned-grace.yml` | `ec2-mark-non-compliant` | Same as above, not already marked | Tags it with `custodian_status` to be stopped later |
| | `ec2-stop-marked` | Unowned instances whose mark has come due | Stops them |
| `ec2/require-imdsv2.yml` | `ec2-require-imdsv2` | Instances that still allow IMDSv1 (`HttpTokens: optional`, endpoint enabled) | Reports only, runs daily as a Lambda |
| `s3/s3-public-or-unencrypted.yml` | `s3-public-or-unencrypted` | Buckets with no default encryption, or without the public access block fully on | Reports only |
| `sg/sg-open-ssh.yml` | `sg-open-administrator-ports` | Security groups with port 22 or 3389 open to `0.0.0.0/0` or `::/0` | Reports only |
 
## Running them
 
Custodian is a pip package in the repo's venv, so activate that first.
 
    source .venv/bin/activate
    custodian validate custodian/ec2/require-imdsv2.yml
    custodian run --dryrun --cache-period 0 -s ~/c7n-out custodian/ec2/require-imdsv2.yml
 
- Always `validate`, then `--dryrun`, then a real run.
- `--cache-period 0` skips Custodian's cache. Without it you can get stale results.
- `-s` writes output **outside the repo**. The output has account and resource IDs in it.
- `-p <policy-name>` runs one policy from a file that has more than one.
## The grace period (`ec2-unowned-grace.yml`)
 
Two policies that work together instead of stopping things on sight:
 
1. `ec2-mark-non-compliant` tags an unowned instance with `custodian_status`, saying
   when it'll be stopped. It skips anything already marked, so running it again
   doesn't reset the clock.
2. `ec2-stop-marked` stops instances whose date has passed. If someone adds an
   `Owner` tag in the meantime, it no longer matches and doesn't get stopped.
`days: 0` is there for testing so the mark comes due right away. For real use, give
people a few days.
 
## Testing
 
A zero doesn't prove a policy works. For each one, I made a known violation (an
instance with IMDSv1 allowed, a group with SSH open to the world, an untagged
instance), confirmed the policy caught it, fixed it, and confirmed it went back to
zero. Wait until a new instance is actually `running` first, since a pending one can
give a false zero.
 
## Running on a schedule (Lambda)
 
`require-imdsv2.yml` has a `mode:` block, so `custodian run` (without `--dryrun`)
deploys it instead of scanning:
 
    mode:
      type: periodic
      schedule: rate(1 day)
      role: arn:aws:iam::{account_id}:role/Custodian-IMDSv2-Role
 
Custodian creates the Lambda (`custodian-ec2-require-imdsv2`) and an EventBridge
scheduled rule that triggers it. `{account_id}` gets filled in at deploy time from
whoever you're logged in as, so no account ID goes into this repo.
 
You make the role yourself, before deploying:
 
- **Trust policy:** principal `lambda.amazonaws.com`, action `sts:AssumeRole`.
- **Permissions:** `ec2:DescribeInstances` and `ec2:DescribeTags` on `*`, plus
  `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents` scoped to
  `/aws/lambda/custodian-*`.
I started with the smallest set I thought it needed. The first run failed with
`UnauthorizedOperation` on `DescribeTags` in the Lambda's logs, so I added just that
one. A `--dryrun` from your laptop won't catch this, because it runs as you, not as
the role.
 
To test without waiting a day, run the function from the Lambda console with an
empty `{}` event and check `/aws/lambda/custodian-ec2-require-imdsv2` in CloudWatch
Logs.
 
### Teardown
 
Deleting it takes more than removing the Lambda:
 
1. The EventBridge rule
2. The Lambda function
3. The CloudWatch log group
4. The IAM role (and its policy, if you made a separate one)
5. Any test instances and security groups you made for positive testing
