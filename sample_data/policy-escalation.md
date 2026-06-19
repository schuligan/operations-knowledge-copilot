# Policy: Escalation

> Synthetic example data for the fictional **Acme Ops** team. Not real.

## Purpose

This policy defines how and when to escalate an issue beyond the on-call
engineer so that problems reach the right people quickly.

## Escalation ladder

1. **Primary on-call** — first responder for all pages.
2. **Secondary on-call** — engaged if the primary does not acknowledge within
   10 minutes, or if the primary explicitly requests help.
3. **Engineering manager** — engaged for any SEV1, or when an incident exceeds
   60 minutes without a clear path to resolution.
4. **Director of Engineering** — engaged for SEV1 incidents exceeding 2 hours,
   or any incident involving potential data loss or a security breach.

## When to escalate early

Escalate without waiting if any of the following are true:

- The incident involves customer data exposure.
- More than one core service is affected at once.
- You are unsure whether the situation is a SEV1.

It is always acceptable to escalate when in doubt. No one is penalized for
escalating a situation that turns out to be minor.

## Security incidents

Suspected security incidents are escalated immediately to the security contact
in addition to the normal ladder, regardless of severity. Do not attempt to
investigate a suspected breach alone.

Related: the [Incident Response runbook](./runbook-incident-response.md).
