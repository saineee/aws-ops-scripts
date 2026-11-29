## What's this change?

## Why?

## How'd I test it?

- [ ] `pytest` passes
- [ ] Ran it for real and the output made sense
- [ ] Tried the stuff that should fail, and errors don't look like success
- [ ] Exit codes are right (non-zero on problems)
- [ ] Works when run from a different directory

## Before merging, double check

- [ ] No account IDs, keys, webhook URLs, or real resource IDs snuck in
- [ ] READMEs still match what the code actually does

## If it touches AWS

- [ ] It still does nothing without `--apply`
- [ ] `--apply` still needs `--expected-account`
- [ ] Did a dry run against a real account and the output made sense
