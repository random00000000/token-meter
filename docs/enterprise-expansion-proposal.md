# Token Meter Enterprise Expansion

## Product position

Token Meter Enterprise gives engineering organizations a trustworthy view of AI
coding-tool adoption, capacity, and operational health without turning developer
activity into surveillance. It is a separate, optional organization product—not
the operating mode or inevitable next state of the personal Token Meter.

The personal Token Meter remains a local-first, standalone, minimal desktop
watermark/widget. It launches quickly, reads supported local provider data,
displays the user's own status, and works fully without an account, organization,
network service, or Enterprise license. Its core window, tray behavior, local
cache, provider adapters, and privacy posture do not depend on Enterprise.

The product should answer:

1. Are teams able to use the tools they have been given?
2. Where are quota, access, reliability, or enablement problems blocking work?
3. Is paid capacity allocated sensibly?
4. Which teams are finding repeatable, responsible ways to benefit from the tools?

It must not claim that token volume equals productivity, compare unlike provider
limits, or reward consumption for its own sake.

## Product-boundary architecture

### Two independent product surfaces

| Surface | Audience and purpose | Data authority | Required dependencies |
| --- | --- | --- | --- |
| Personal Token Meter | Individual's quiet desktop watermark/widget for current provider limits, resets, and freshness | Local user and local provider data | None beyond the installed app and supported local provider |
| Enterprise web dashboard | Leaders, platform teams, FinOps, and authorized admins viewing organization aggregates, trends, capacity, cost/ROI context, and team-level insights | Organization tenant and its configured provider/admin sources | Enterprise account, authenticated web service, tenant configuration |
| Optional organization connection in the meter | Individual consent, policy preview, connection state, and pause/disconnect controls | User for consent; tenant for published policy | Explicit user action after an organization invitation |

The personal meter is not an Enterprise agent, required enrollment client, device
management tool, or background telemetry service. Installing it does not create
an organization identity, and an Enterprise administrator cannot remotely turn
on sharing, change local refresh behavior, inspect local files, or disable the
personal meter.

Enterprise should source organization data from documented provider admin/billing
integrations whenever possible. The optional meter connection is a narrow
supplement for a validated use case, not the default Enterprise ingestion path.
The web dashboard must remain useful when no employees connect their meters.

### Process and repository boundaries

- Keep the personal application, local cache, and local provider adapters free of
  Enterprise service dependencies. Enterprise availability or outages cannot
  block startup, refresh, tray rendering, or offline cached status.
- Put organization ingestion, aggregation, tenant policy, RBAC, audit, and web UI
  behind a separate service boundary and release lifecycle.
- Share only a small versioned schema package for common meter semantics. Do not
  share persistence implementations, credentials, or raw provider parsers across
  the desktop/service boundary.
- Keep Enterprise code and configuration out of the personal binary unless the
  user installs or enables a clearly labeled connector module. If a connector is
  bundled later, it remains dormant, performs no network discovery, and sends
  nothing before explicit connection and consent.
- Enterprise feature flags are tenant-scoped on the server. They cannot alter
  personal-meter functionality.

### Data contracts

There are three deliberately separate contracts:

1. **Local snapshot:** the existing normalized personal `UsageSnapshot`, stored
   locally and never implicitly serializable to Enterprise.
2. **Organization-source record:** server-side data from an official provider
   admin API, billing export, license directory, or customer warehouse. It
   includes tenant, provider, source, unit, reporting scope/window, collection
   and ingestion timestamps, and schema version.
3. **Consented meter contribution:** an allowlisted, minimal envelope constructed
   from—not equal to—the local snapshot. It may contain a pseudonymous membership
   ID, provider ID, coarse activity/capacity bucket, permitted meter values and
   reset semantics, event timestamp, schema version, and sanitized status code.

The connector must build the contribution from an explicit allowlist; it must
never upload a raw snapshot or local source record. Server validation rejects
unknown fields, unsupported schema versions, unexpected precision, or content
payloads. Every accepted record records its source and consent receipt. Aggregated
views preserve provider-specific units and freshness.

The Enterprise API should separate:

- control plane: tenant policy, roles, provider connections, consent versions;
- ingestion plane: authenticated provider pulls/imports and optional contributions;
- analytics plane: cohort-safe aggregates and trend queries;
- audit plane: append-only access, export, policy, and consent events.

No dashboard query should have direct access to provider credentials or raw
desktop contributions.

### Authentication and tenant boundaries

- Personal Token Meter requires no Token Meter account. Local provider
  authentication stays local and is never reused as Enterprise authentication.
- Enterprise web users authenticate through tenant SSO (OIDC/SAML); bootstrap
  admins may use a tightly controlled temporary account until SSO is configured.
- Organization membership and groups come from SCIM or tenant-managed directories.
  A user invitation alone does not grant data-sharing consent.
- Optional meter connection uses a browser-based, short-lived authorization flow
  with PKCE and an organization-specific audience. The desktop receives a
  revocable connector token, not an admin credential or provider token.
- Bind every server object, credential, query, cache key, export, and audit event
  to an immutable tenant ID. Enforce tenant scope in server-side authorization
  and storage policies, not only in UI filters.
- Encrypt tenant-specific provider credentials with separate key context, rotate
  them independently, and never send them to desktop clients.
- Pseudonymous member IDs used for contributions must be tenant-specific so the
  service cannot correlate a person across organizations.
- Test cross-tenant access and cache isolation as release-blocking security cases.

### Consent and connection lifecycle

The normal personal experience contains no organization prompts until the user
chooses **Connect to organization** or follows a trusted invitation. Connection
is optional and cannot be a prerequisite for viewing local usage.

The connection flow:

1. Open the organization's authenticated web consent page.
2. Show verified organization identity, purpose, allowed fields and precision,
   recipient roles, retention, cohort threshold, leaderboard status, and policy
   version.
3. Preview a representative payload using the user's current local data without
   transmitting it.
4. Ask separately for aggregate contribution, identified support diagnostics,
   and Team Momentum participation. No consent is preselected or bundled.
5. Return to the unchanged meter with a small connection indicator and links to
   **What is shared**, **Pause**, and **Disconnect**.

The meter continues to prioritize the user's personal status; it does not grow
into an employee dashboard. Pausing or disconnecting immediately stops new sends,
revokes the connector token, and leaves local provider connections, cache, and
history intact. The Enterprise service handles deletion of eligible contributed
records and shows the result. A tenant policy change that expands fields,
precision, purpose, recipients, or retention requires fresh consent before new
data is sent.

### Deployment and onboarding

Enterprise onboarding should not require repackaging or centrally managing the
personal meter:

1. Create the isolated tenant and region; accept prohibited-use and data-processing
   terms.
2. Configure SSO, initial roles, SCIM/groups, retention, cohort thresholds, and
   audit destination.
3. Connect official provider admin/billing sources using least-privilege scopes.
4. Validate identity coverage, units, windows, freshness, and sample aggregates
   in an admin-only staging view.
5. Publish a plain-language employee policy and launch the aggregate dashboard.
6. Only if a validated data gap remains, invite users to the optional meter
   connector as a separate pilot.

Support SaaS first with tenant isolation and regional controls. A future
customer-managed deployment must use the same contracts and privacy controls; it
must not gain privileged access to local meters. Desktop deployment may remain
consumer-style or be distributed through normal software management, but silent
organization enrollment, preset consent, hidden command-line enrollment, and
certificate-based interception are unsupported.

## Target users and jobs

| User | Primary job | What they should not receive |
| --- | --- | --- |
| Developer | Understand personal usage, limits, freshness, and voluntary team contribution | Hidden monitoring or individual performance scoring |
| Team lead | Spot access, quota, adoption, and reliability issues; share practices | Prompt content, source code, or involuntary individual rankings |
| Engineering/platform leader | Plan seats and capacity; measure rollout and enablement | A universal cross-provider "token productivity" score |
| FinOps/procurement | Relate licensed capacity and spend to active use and avoidable waste | Developer-level behavioral surveillance |
| Security/privacy admin | Set collection, retention, export, and visibility policy | Content payloads or credentials |
| Organization admin | Manage providers, groups, roles, and consent configuration | Authority to silently weaken mandatory privacy boundaries |

## Experience concepts

### Organization dashboard

The default view is an aggregate health dashboard, not a people table.

- Provider cards: connected seats, active seats, available provider-reported
  limits, reset windows, freshness, errors, and source.
- Capacity: seats assigned versus recently active, teams frequently near a real
  provider limit, and unused paid capacity. Different providers remain separate.
- Adoption: weekly active users and sustained active teams, shown as trends and
  cohorts rather than raw token contests.
- Operational health: stale clients, collection failures, rate limits, sign-in
  problems, and provider outages.
- Enablement: voluntary outcome signals such as completed learning challenges,
  shared reusable workflows, or user-reported time saved.
- Privacy status: coverage, consent rate, retention policy, aggregation threshold,
  and exactly which fields the organization receives.

Drill-down should follow organization structure only where group size meets the
configured privacy threshold. Small groups roll up to a larger unit.

### Team view

A team lead sees team-level trends, provider capacity, blockers, and volunteered
recognition. Individual usage is absent by default. If an organization enables
identified reporting for a legitimate operational purpose, it requires explicit
policy disclosure, a narrow role permission, audit logging, and a separate
employee consent or approved workplace basis appropriate to the jurisdiction.

### Opt-in leaderboard

Call the feature **Team Momentum**, not "top token users." It is off by default
for both the organization and each participant.

Possible boards:

- Responsible consistency: active in several distinct weeks without repeated
  avoidable limit exhaustion.
- Learning and sharing: completed enablement activities, published approved
  reusable recipes, or peer-validated contributions.
- Team improvement: aggregate increase in healthy adoption or reduction in
  tool-access blockers from the team's own baseline.
- Effective capacity use: staying within available capacity while maintaining a
  user-supplied or system-integrated outcome signal.

Users choose a display name and can leave at any time. Rank only among consenting
participants, show the cohort size and scoring explanation, and offer unranked
badges or personal goals. Never rank raw tokens, spend, prompts, hours online, or
percentage of quota exhausted. Do not expose exact individual usage values.

### Responsible motivation

"Token-maxing" should mean getting more useful work and learning from available
capacity—not burning the maximum number of tokens.

- Prefer personal baselines and team goals over global competition.
- Celebrate first useful adoption, sustained learning, reusable practices, and
  removal of blockers.
- Use neutral capacity nudges: "You have room to experiment" or "This limit is
  nearly reached; plan the remaining window."
- Avoid streaks that pressure after-hours use.
- Cap recognition frequency and rotate categories so one usage style cannot
  dominate.
- Pair every volume signal with context, freshness, and an explicit statement
  that it is not a productivity measure.

## Metrics and honest interpretation

### Recommended

| Metric | Interpretation | Guardrail |
| --- | --- | --- |
| Connected/eligible seats | Rollout coverage | Distinguish connection from activity |
| Weekly/monthly active seats | Adoption | A binary provider activity signal is preferred |
| Provider-reported usage/limit | Capacity pressure | Preserve unit, window, reset, and source |
| Near-limit seat/team rate | Potential capacity blocker | Never compare unlike provider windows |
| Unused assigned seats | Procurement opportunity | Use a generous inactivity window |
| Collection freshness/error rate | Data quality and operational health | Surface stale and partial coverage |
| Opt-in participation rate | Reach of voluntary programs | Never treat refusal as a negative outcome |
| Enablement completion | Learning investment | Do not infer skill from token volume |
| Voluntary outcome pulse | User-perceived utility | Label as self-reported |
| Approved delivery integration | Team outcome context | Aggregate; do not attribute code output to a person |

Where providers expose only cost, requests, credits, percentages, or coarse
activity, keep those units. Unknown values remain unknown. A cross-provider
overview may summarize connection and health, never add tokens to credits or
convert quota percentages into invented counts.

### Explicitly prohibited

- Productivity, performance, promotion, or disciplinary scores derived from usage.
- Prompt, completion, repository, file, keystroke, or shell-history collection.
- "Idle," working-hours, or time-at-keyboard inference.
- Hidden individual ranking or manager-only deanonymization.
- Estimated token counts presented as provider facts.
- Rewards based on maximum spend, raw consumption, or limit exhaustion.

## Roles and permissions

Use least privilege and separate administration from viewing.

| Role | Permissions |
| --- | --- |
| Member | Personal view; inspect shared-data preview; opt in/out; export/delete eligible personal contribution |
| Team lead | Aggregated team dashboard and opted-in Team Momentum board |
| Analyst/FinOps | Organization aggregates, seat/cost allocation, and exports with minimum cohort enforcement |
| Provider admin | Configure official provider integrations; cannot view developer metrics by default |
| Privacy admin | Configure allowed fields, retention, consent text, aggregation threshold, and deletion |
| Organization owner | Assign roles and groups; cannot bypass prohibited collection or audit controls |
| Auditor | Read configuration changes, access events, exports, and consent history |

Sensitive actions require recent authentication. Log policy changes, exports, and
access to any identified data. Support SSO/SAML or OIDC and SCIM after the first
validated enterprise pilot; enforce server-side authorization.

## Privacy and consent defaults

- Enterprise sharing is **off by default** and visually separate from local meters.
- The personal meter remains fully functional without Enterprise enrollment.
- Joining an organization does not automatically upload local usage.
- Prefer provider-admin aggregate APIs, billing exports, and license directories
  over desktop reporting.
- If a desktop contribution is necessary, show a field-level preview before opt-in:
  provider ID, coarse activity bucket, meter unit/value if allowed, reset time,
  timestamp, client version, and sanitized error category.
- Never upload credentials, account tokens, prompts, completions, source code,
  filenames, repository names, command lines, or raw local event files.
- Separate consent for aggregate analytics, identified operational support, and
  leaderboard participation. Leaderboard consent cannot be bundled with access.
- Default reporting is aggregated with a minimum cohort of five; use a larger
  configurable threshold for higher-risk organizations.
- Default raw contribution retention: 30 days. Default aggregates: 13 months.
  Shorter policies override these. Deletion and opt-out stop future contribution;
  delete eligible identified history promptly.
- Make policy, purpose, recipient roles, retention, and last transmission visible
  in the desktop app. Provide a one-click pause.
- Treat consent as revocable and avoid relying on consent alone where employment
  law makes it inappropriate; require customer legal/privacy review by region.
- Telemetry for Token Meter product improvement remains separate and opt-in.

## Anti-gaming and safety

- Do not use raw usage volume in rank formulas.
- Require multiple dimensions for recognition, including a non-volume outcome or
  learning signal.
- Normalize team improvement against its own baseline; do not favor teams with
  more seats or more expensive plans.
- Use minimum sample sizes, delayed publication, and broad bands instead of exact
  values.
- Cap points per period and ignore repeated events that add no new outcome.
- Detect impossible or mechanically repeated submissions; quarantine rather than
  publicly accuse.
- Let peers or leads validate shared-practice contributions, with a visible,
  appealable rubric.
- Do not rank teams with materially different access, role needs, or provider
  availability in one cohort.
- Run periodic fairness reviews for timezone, role, accessibility, leave, contract
  status, and team-size effects.
- Never make leaderboard results available to HR/performance workflows.

## Data sources and integration constraints

Priority order:

1. Documented provider organization/admin usage or billing APIs.
2. Documented provider exports and organization license directories.
3. Customer-controlled warehouse or FinOps data with an explicit schema.
4. Minimal, consented desktop contribution of normalized aggregates.

Every record carries provider, source type, collected-at time, ingestion time,
schema version, unit, scope, window/reset semantics, and freshness. Provider
connectors remain isolated and feature-flagged. Validate all payloads, use
timeouts and bounded retries, and expose partial/stale states.

The current Codex and Claude Code local adapters are useful for a user's personal
meter but are not sufficient evidence for organization-wide reporting. Local
session files are incomplete, version-sensitive, and tied to one device. Do not
silently repurpose them for enterprise upload. A provider-specific enterprise
adapter should ship only after its official data access, license terms, rate
limits, identity mapping, and semantics are documented and contract-tested.

Identity mapping should use organization-managed immutable IDs. Email and provider
account identifiers should be encrypted or pseudonymized where possible, never
placed in analytics event bodies or logs. Keep credentials in a server-side
secret manager and desktop secrets in the operating-system credential store.

## Billing and ROI framing

Sell visibility and capacity management, not employee scoring.

Customer value:

- Reduce paid-but-unused seats and discover access/configuration blockers.
- Identify teams whose legitimate demand repeatedly exceeds available capacity.
- Shorten rollout troubleshooting with freshness and adapter diagnostics.
- Demonstrate enablement reach without collecting work content.
- Give procurement an auditable source trail for provider-reported spend/capacity.

Suggested packaging:

- Per eligible or active seat, with dashboard, SSO, policy controls, and standard
  retention included.
- Higher tier for SCIM, warehouse export, longer aggregate history, custom roles,
  and audit integrations.
- Do not price on tokens ingested or reward higher consumption.

ROI reports should show avoidable license cost, reclaimed seats, blocker days,
adoption coverage, and user- or customer-supplied outcome measures. Present
assumptions and ranges. Do not claim code output, time saved, or financial return
from token volume alone.

## Phased plan

### Phase 0 — Validation and governance

- Interview developers, team leads, platform, FinOps, security, privacy, and works
  council/employee representatives where applicable.
- Validate three jobs: seat optimization, capacity blockers, and rollout health.
- Define prohibited uses contractually and in product controls.
- Produce a provider data-availability matrix before promising integrations.
- Prototype the dashboard and consent preview with synthetic data.

Exit: two design partners approve the privacy model and can name a decision the
dashboard improves without individual surveillance.

### Phase 1 — Aggregate enterprise MVP

- Build the separate organization service, tenant model, authenticated web
  dashboard, and official provider integrations outside the personal desktop
  runtime. No Enterprise backend code is required in the desktop repository until
  the boundary and contracts are approved.
- Organization/provider connection, aggregate provider cards, seat activity,
  freshness, error health, capacity trends, RBAC, audit log, retention controls,
  and CSV export with cohort enforcement.
- Do not add desktop enrollment in this phase. The web dashboard must prove useful
  from organization sources alone.
- Synthetic fixtures and contract tests for every source.

Exit: dashboard decisions are traceable to authoritative sources; stale, partial,
signed-out, rate-limited, malformed, and unavailable states are tested.

### Phase 2 — Consented team insights

- Minimal desktop contribution only if Phase 1 evidence shows it is necessary.
- Add the optional connector behind an explicit personal action, using the
  contribution contract, PKCE flow, field preview, and revocable tenant-scoped
  token. Preserve the meter's existing layout and standalone behavior.
- Field-level preview, granular consent, pause, deletion, minimum cohorts, team
  aggregation, and voluntary outcome pulse.
- SSO/SCIM and customer-controlled group mapping.

Exit: opt-out is verified end to end, small cohorts cannot be inferred, and a
privacy/security review approves the data-flow diagram.

### Phase 3 — Team Momentum pilot

- Organization-level feature flag plus individual opt-in.
- Unranked goals first, then a small set of capped, explainable team-level boards.
- Fairness review, anti-gaming monitoring, appeal path, and explicit separation
  from HR systems.

Exit: the pilot improves learning or removes blockers without increasing
avoidable consumption, after-hours pressure, or participant discomfort.

### Phase 4 — Scale and integrations

- Additional official providers, customer warehouse export, audit/SIEM events,
  regional data residency, and advanced cost allocation.
- Add outcome integrations only when customers can configure them without sharing
  content or creating individual performance scoring.

## MVP decisions still requiring validation

1. Which official provider organization APIs expose trustworthy usage or seat
   activity to the intended design partners?
2. Is the first buyer platform engineering, FinOps, or procurement?
3. Which outcome signal is useful enough to contextualize adoption without
   collecting work content?
4. Should the first Team Momentum pilot be team-only, or include pseudonymous
   individual participation?
5. Which jurisdictions and employee-representation requirements constrain the
   first launch?

Until those answers are known, implementation should stop at synthetic prototypes
and a provider data-availability investigation rather than building an ingestion
backend.
