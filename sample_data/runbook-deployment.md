# Runbook: Deployment & Release

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## Release windows

Acme Ops deploys to production Monday through Thursday, between 10:00 and 16:00
in the team's primary timezone. Friday deploys are discouraged because on-call
coverage is thinner over the weekend. No production deploys occur during a
declared change freeze.

## Standard deployment steps

1. Merge the change to `main` after at least one approving review.
2. CI must be green: unit tests, integration tests, and the linter all pass.
3. Deploy to **staging** and run the smoke-test suite.
4. Promote to production using a canary: 5% of traffic for 15 minutes.
5. Watch error rate and latency dashboards during the canary window.
6. If metrics are healthy, roll forward to 100%. Otherwise, roll back.

## Rolling back

A rollback re-points production at the previous known-good build. To roll back:

1. Run the rollback command for the affected service.
2. Confirm the previous build is serving traffic.
3. Announce the rollback in the deployment channel.
4. Open a ticket describing why the deploy failed.

Rollbacks should complete within 5 minutes. If a rollback itself fails, declare
a SEV2 incident and follow the [Incident Response runbook](./runbook-incident-response.md).

## Database migrations

Migrations must be **backward compatible** so the previous build keeps working
during a canary. Use the expand-then-contract pattern: add new columns first,
deploy code that writes to both, then remove old columns in a later release.
