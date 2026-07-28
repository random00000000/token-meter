# Enterprise Pilot Control-Plane Prototype

This milestone is a local, deterministic sales and product demonstrator. It is a
separate package from the personal Token Meter and is not a production service.

## Demonstrated capabilities

- Tenant-scoped dashboard access with simulated `viewer`, `executive`, and
  `admin` roles.
- Provider-specific budgets with configurable watch and critical thresholds.
- Executive/team aggregate views, adoption trends, responsible team insights,
  and synthetic cost-planning signals.
- Executive CSV export for a presentation or downstream report prototype.
- Privacy-first onboarding state and an explicit consent policy showing that
  personal-meter contribution was not requested.
- Admin-only audit-event view backed by deterministic in-memory fixtures.
- Inactive connection placeholders for official provider admin APIs and billing
  exports, each marked `not-configured` and authorization-required.

Run locally:

```bash
python -m token_meter_enterprise
```

The role links are a UI demonstrator, not authentication. The server binds to
`127.0.0.1` by default. It has no write/ingestion endpoint and makes no external
calls.

## Deliberately absent

- External login, SSO, SAML, OIDC, SCIM, or user provisioning.
- Provider API calls, billing imports, OAuth grants, or credentials.
- Tenant databases, secret persistence, background jobs, or telemetry.
- Durable or tamper-evident audit storage.
- Email, Slack, webhook, or operating-system alert delivery.
- Personal desktop-meter enrollment, reading, upload, or remote configuration.
- Production consent capture or legal-policy acceptance.

The personal Token Meter remains a local-first, no-account watermark/widget. This
prototype does not import its application, storage, or provider modules and does
not change its UI, startup, refresh, cache, or privacy behavior.

## Production requirements

Before a pilot handles real organization data:

1. Approve provider-specific official admin/billing contracts, scopes, rate
   limits, units, identity semantics, and sanitized contract fixtures.
2. Add real tenant authentication and server-enforced RBAC through reviewed
   SSO/OIDC/SAML and SCIM designs.
3. Add a tenant-isolated database, migrations, encrypted secret manager, regional
   controls, backup/restore, and deletion workflows.
4. Store audit events append-only with integrity, retention, access/export
   controls, and SIEM integration.
5. Build a versioned consent/policy service with re-consent, revocation, and
   jurisdiction-specific privacy review.
6. Validate alert evaluation, deduplication, acknowledgement, routing, retries,
   quiet hours, and escalation without rewarding wasteful usage.
7. Threat-model and test cross-tenant access, authorization bypass, cache
   isolation, export permissions, injection, and provider payload drift.
8. Obtain explicit authorization and credentials before enabling any external
   connection or live data collection.
