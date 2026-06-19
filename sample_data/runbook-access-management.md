# Runbook: Access Management

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## Principle of least privilege

Acme Ops grants the minimum access needed for a role. Broad admin access is
time-boxed and reviewed quarterly. Standing production access is limited to the
on-call rotation and the platform team.

## Requesting access

1. Open an access-request ticket describing the resource and the reason.
2. The resource owner approves or denies within 2 business days.
3. Approved access is granted through the central identity provider, never by
   sharing credentials directly.

## Onboarding a new teammate

When a new teammate (for example, "Alex" or "Jordan") joins:

- Create their account in the identity provider.
- Add them to their team's default access group only.
- Schedule a security-awareness walkthrough in their first week.

## Offboarding

When someone leaves the team, their access is revoked the same day. The
offboarding checklist covers the identity provider, the code host, the paging
tool, and any third-party dashboards.

## Secrets handling

- Never paste secrets into tickets, chat, or the knowledge base.
- Secrets live only in the secrets manager and are referenced by name.
- Rotate any secret that may have been exposed, and review where else it was used.

A suspected secret leak is treated as a security incident — escalate immediately
per the [Escalation Policy](./policy-escalation.md).
