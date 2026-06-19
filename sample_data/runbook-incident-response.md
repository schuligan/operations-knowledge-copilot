# Runbook: Incident Response

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## Severity levels

Acme Ops uses four severity levels for production incidents:

- **SEV1** — full outage or data loss. Customer-facing service is down for all users.
- **SEV2** — major degradation. A core feature is broken or slow for many users.
- **SEV3** — minor degradation affecting a subset of users; a workaround exists.
- **SEV4** — cosmetic or low-impact issue with no customer effect.

## Who to page

- SEV1 and SEV2 page the on-call engineer immediately via the paging tool.
- SEV3 is handled during business hours by the owning team.
- SEV4 is logged as a normal ticket; no paging.

The current on-call rotation is published in the team calendar. If the primary
on-call does not acknowledge within 10 minutes, the alert escalates to the
secondary on-call, then to the engineering manager.

## Declaring an incident

1. Create an incident channel named `inc-YYYYMMDD-short-summary`.
2. Assign an Incident Commander (IC). The IC coordinates; they do not fix.
3. Post the severity, impact summary, and current status every 30 minutes.
4. Open a status-page entry for SEV1/SEV2 within 15 minutes.

## Resolution and follow-up

- An incident is **resolved** once the customer impact has stopped.
- A blameless post-incident review is mandatory for every SEV1 and SEV2 and is
  due within 5 business days.
- Action items from the review are tracked to completion by the owning team.

See also: the [On-Call Handbook](./faq-on-call.md) and the
[Escalation Policy](./policy-escalation.md).
