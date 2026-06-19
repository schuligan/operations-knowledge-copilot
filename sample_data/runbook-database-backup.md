# Runbook: Database Backup & Restore

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## Backup schedule

The primary database is backed up on the following schedule:

- **Full backup** nightly at 02:00.
- **Incremental backup** every hour on the hour.
- Backups are retained for 30 days, then automatically pruned.

Backups are stored in a separate region from the primary database so that a
regional outage does not take out both the database and its backups.

## Verifying a backup

A backup that has never been restored is not a backup you can trust. Acme Ops
runs an automated restore drill weekly: a recent backup is restored into a
throwaway environment and a row-count check is run against expected ranges.

## Restoring from backup

1. Identify the target restore point (the most recent full backup plus any
   incrementals up to the desired time).
2. Provision a fresh database instance — never restore over a live primary.
3. Apply the full backup, then replay incrementals in order.
4. Run integrity checks before redirecting any traffic.
5. Cut traffic over during a maintenance window once verified.

## Point-in-time recovery

Point-in-time recovery is supported within the 30-day retention window. Recovery
to a timestamp older than 30 days is not possible because the underlying
backups have been pruned.

If a restore is needed because of suspected data corruption, declare an incident
and follow the [Incident Response runbook](./runbook-incident-response.md).
