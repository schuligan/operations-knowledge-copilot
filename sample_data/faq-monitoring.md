# FAQ: Monitoring & Alerts

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## What are the golden signals?

Acme Ops monitors four golden signals for every core service:

- **Latency** — how long requests take, tracked at the median and 95th/99th
  percentiles.
- **Traffic** — request rate.
- **Errors** — rate of failed requests.
- **Saturation** — how full the service is (CPU, memory, queue depth).

## What makes a good alert?

A good alert is **actionable** and tied to customer impact. Every alert links to
a runbook describing what to do. Alerts that fire repeatedly without action are
tuned or removed, because alert fatigue is a real reliability risk.

## What are the default thresholds?

These are starting points, tuned per service over time:

- Error rate above 2% for 5 minutes pages the on-call.
- 99th-percentile latency above 1 second for 10 minutes pages the on-call.
- Saturation above 85% for 15 minutes opens a non-paging warning.

## Who owns dashboards?

Each team owns the dashboards for the services it runs. The platform team owns
shared infrastructure dashboards. Dashboards are reviewed after every SEV1/SEV2
incident to confirm they would have surfaced the problem early.

When an alert fires, start with the linked runbook. For anything urgent, follow
the [Incident Response runbook](./runbook-incident-response.md).
