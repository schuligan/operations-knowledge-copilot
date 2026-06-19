# FAQ: Customer Support Handoffs

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## When does support escalate to engineering?

Support escalates to the engineering on-call when:

- A customer reports an outage that is not already a known incident.
- A bug causes data to be incorrect (not just a UI annoyance).
- A workaround is not available and the customer is blocked.

Cosmetic issues and feature requests do **not** page engineering; they are filed
as normal tickets and triaged weekly.

## What information should an escalation include?

A good escalation from support to engineering includes:

1. The customer account identifier (use the internal id, never paste secrets).
2. A clear description of expected vs. actual behavior.
3. The time the issue started and how many users are affected.
4. Steps already tried, including any workaround offered.

## How are customer-facing status updates handled?

For SEV1 and SEV2 incidents, the Incident Commander owns the status page. Support
links customers to the public status page rather than relaying details directly,
so messaging stays consistent. See the
[Incident Response runbook](./runbook-incident-response.md).

## What is the target first-response time?

The target first-response time for a new support ticket is 4 business hours.
Urgent, outage-related tickets are responded to immediately and escalated per the
[Escalation Policy](./policy-escalation.md).
