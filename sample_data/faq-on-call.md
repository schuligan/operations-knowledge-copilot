# FAQ: On-Call

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## How long is an on-call shift?

An on-call shift runs for one week, handed over every Monday at 10:00. The
outgoing on-call writes a short handover note covering open incidents and any
flaky alerts.

## What is the expected acknowledgement time?

The on-call engineer is expected to acknowledge a page within 10 minutes. If
they do not, the alert escalates to the secondary on-call automatically.

## Can I swap a shift?

Yes. Shift swaps are arranged directly between engineers and recorded in the
on-call calendar at least 48 hours in advance when possible. Let your manager
know so coverage stays visible.

## What do I do for a non-urgent alert at night?

If an alert is not customer-impacting (SEV3 or SEV4), snooze it and address it
during business hours. Only SEV1 and SEV2 justify waking someone up.

## Where do I find the runbooks?

All runbooks live in the team knowledge base. Start with the
[Incident Response runbook](./runbook-incident-response.md) for anything urgent.

## Who covers if I'm sick?

Notify your manager and the secondary on-call as early as possible. The
secondary becomes primary; the manager arranges a replacement secondary.
