# AGENTS.md

## Project

**Token Meter** is a small, cross-platform desktop app that shows AI coding-tool usage at a glance. It should launch when the user signs in and make current usage levels understandable without opening Codex, Claude Code, or another provider's dashboard.

Repository: https://github.com/random00000000/token-meter.git

## Product goals

- Support Windows, macOS, and Linux from one maintainable codebase.
- Start quickly, use little memory and CPU, and remain unobtrusive.
- Present the most useful status in a tray/menu-bar icon and a compact popover.
- Support Codex, Claude Code, and additional providers through adapters.
- Show what the provider actually reports. Never invent token counts or convert unrelated limits into fake precision.
- Keep credentials and raw usage data local by default.
- Make degraded states clear: signed out, unsupported, stale, rate-limited, offline, or unavailable.

## Initial user experience

The system-tray/menu-bar view should answer these questions within a few seconds:

1. Which providers are connected?
2. How much usage remains for each known limit or window?
3. When does each limit reset?
4. Is the displayed data fresh?
5. Is anything close to its limit?

The compact window should include:

- A provider row with icon, name, connection state, and last refresh time.
- One meter per provider-reported limit (for example session, rolling window, weekly, monthly, credits, or spend).
- Used and remaining values where both are known.
- Reset time in the user's local timezone.
- Manual refresh and settings actions.
- An accessible text status in addition to color.

Do not imply that different providers' quotas are directly comparable. A combined overview may summarize health, but provider-specific units and reset rules must remain visible.

## MVP scope

- Desktop tray/menu-bar app.
- Windows, macOS, and Linux builds.
- Launch-at-login setting.
- Provider connection and disconnection.
- Codex and Claude Code adapters.
- Manual refresh and conservative background refresh.
- Local cache so the last known status is available offline and visibly marked stale.
- Threshold notifications that are opt-in and deduplicated.
- Diagnostics view with sanitized errors and adapter status.

Not in the first release unless explicitly requested:

- Cloud accounts or cross-device sync.
- Team billing dashboards.
- Automatic purchases or plan upgrades.
- Uploading prompts, completions, or source code.
- A single synthetic "token balance" that hides provider differences.

## Architecture

Keep a strict separation between:

- **Core domain**: normalized usage concepts, freshness, thresholds, reset times, and errors.
- **Provider adapters**: discovery, authentication, collection, parsing, and provider-specific semantics.
- **Desktop shell**: tray/menu-bar lifecycle, launch at login, notifications, updater, and window management.
- **UI**: rendering normalized data and provider-specific detail without performing collection.
- **Persistence**: preferences, encrypted secrets, and a versioned local usage cache.

Provider adapters must implement a shared contract conceptually equivalent to:

```ts
interface UsageProvider {
  id: string;
  displayName: string;
  capabilities(): Promise<ProviderCapabilities>;
  connectionStatus(): Promise<ConnectionStatus>;
  collectUsage(signal?: AbortSignal): Promise<UsageSnapshot>;
  connect?(): Promise<void>;
  disconnect?(): Promise<void>;
}
```

The normalized snapshot should preserve source semantics:

```ts
type UsageSnapshot = {
  providerId: string;
  accountLabel?: string;
  collectedAt: string;
  source: "official-api" | "local-cli" | "local-file" | "manual";
  meters: UsageMeter[];
  warnings?: ProviderWarning[];
};

type UsageMeter = {
  id: string;
  label: string;
  unit: "tokens" | "requests" | "credits" | "currency" | "percent" | "unknown";
  used?: number;
  limit?: number;
  remaining?: number;
  resetAt?: string;
  windowLabel?: string;
};
```

Unknown values must remain unknown. Adapters may expose provider-specific metadata, but the core UI must work without it.

## Provider integration rules

- Prefer documented, official, stable APIs.
- If no usage API exists, use only local data the installed CLI legitimately exposes.
- Never scrape private web endpoints or bypass authentication controls.
- Never read broad shell history, prompt content, source files, or unrelated application data.
- Treat CLI output and local files as untrusted input; validate schemas and handle version drift.
- Record the collection source and timestamp for every snapshot.
- Keep provider failures isolated so one broken adapter cannot break other meters.
- Place every provider behind a feature flag until its behavior is tested.
- Document known gaps and provider-dependent limitations in the UI and README.

## Security and privacy

- Do not log access tokens, cookies, authorization headers, prompts, completions, source code, or full account identifiers.
- Store secrets with the operating system credential store: Windows Credential Manager, macOS Keychain, and Secret Service/libsecret on Linux.
- Never store secrets in plain-text configuration, logs, fixtures, screenshots, or Git.
- Request the smallest permissions necessary and explain them before connection.
- Redact sensitive values from errors before persistence or display.
- Keep telemetry off by default. Any future telemetry must be opt-in, documented, and free of usage content and credentials.
- Make disconnect remove stored credentials for that provider.

## Cross-platform requirements

- Do not hard-code path separators, home directories, executable extensions, tray behavior, or shell assumptions.
- Use platform APIs or well-supported abstractions for autostart, notifications, secure storage, and app data directories.
- The app must remain useful when a tray is unavailable; provide a normal window fallback.
- Test high-DPI scaling, dark/light themes, keyboard navigation, screen readers, and reduced motion.
- Use local timezone for display and UTC ISO 8601 timestamps internally.
- Package signed/notarized builds when release credentials are available; do not weaken operating-system security warnings as a workaround.

## Performance and reliability budgets

- Idle CPU should be effectively zero between scheduled refreshes.
- Avoid background polling more often than the provider permits or the product needs.
- Target a small idle memory footprint and measure regressions.
- Network and CLI collection must use timeouts, cancellation, bounded retries, and jittered backoff.
- Cache writes must be atomic and schema-versioned.
- Startup must never block indefinitely on network or provider processes.
- A stale cached snapshot is preferable to an empty or frozen UI, provided it is clearly labeled.

## Update and launch-at-login invariant

Users who enable launch at login must start the currently installed Token Meter
build after an update. They must not remain pinned to an old executable, install
directory, module entry point, or removed launcher and silently miss new
features.

For every packaging, installer, updater, executable-name, entry-point, or
install-location change:

1. Treat the launch-at-login registration as part of the update, not as a
   one-time setup step.
2. Reconcile an enabled registration with the current packaged executable after
   the updated build starts successfully.
3. Replace or remove stale registrations that target the previous build or
   location. Do not leave parallel startup entries.
4. Preserve user intent: repair startup only when launch at login is enabled,
   and never silently re-enable it after the user opts out.
5. Verify the platform registration points to the current build:
   - Windows: current-user `Run` value.
   - macOS: LaunchAgent `ProgramArguments`.
   - Linux: XDG autostart `Exec` command.
6. Test paths containing spaces, upgrade-in-place behavior, moved installs,
   opt-out persistence, stale-entry replacement, and uninstall cleanup.
7. Before calling an update complete, launch through the actual startup
   registration or inspect it directly and confirm that the running version is
   the newly installed build.

The packaged Windows app currently reconciles its enabled `Run` entry during
startup. Preserve that behavior when changing startup or packaging code, and
extend the same update guarantee to future macOS and Linux installers.

## Development workflow

Before making changes:

1. Read this file and the relevant provider documentation.
2. Inspect the current implementation and tests; do not create parallel systems.
3. State assumptions when provider behavior is undocumented or ambiguous.

While making changes:

- Keep changes narrow and provider-independent where practical.
- Add or update tests with behavior changes.
- Use typed boundaries and explicit error states.
- Keep UI copy honest about uncertainty and freshness.
- Preserve unrelated user changes in the worktree.

Before considering work complete:

1. Run formatting, linting, type checks, unit tests, and relevant integration tests.
2. Exercise affected behavior on every available operating system or CI runner.
3. Verify offline, signed-out, stale-cache, timeout, malformed-data, and rate-limit states.
4. Check that logs and fixtures contain no secrets.
5. Update README/user-facing documentation for changed setup or limitations.
6. For packaged updates, verify that an enabled launch-at-login registration
   starts the new build and that a disabled registration remains disabled.

## Testing expectations

- Unit-test normalization, reset calculations, threshold transitions, cache migration, and redaction.
- Use fixture-driven contract tests for every provider adapter.
- Fixtures must be synthetic and sanitized.
- Mock provider APIs and CLI processes in normal tests; do not require personal accounts.
- Add smoke tests for tray lifecycle, popover rendering, autostart settings, and secure-storage integration.
- CI should cover Windows, macOS, and Linux for all supported release targets.
- Provider parsers need fixtures for supported versions and graceful tests for unknown versions.

## Git and release conventions

- Default branch: `main`.
- Feature branches should use the `codex/` prefix when created by Codex.
- Use focused commits with imperative messages.
- Do not commit generated packages, credentials, local caches, or platform signing material.
- Pull requests should describe user impact, tests performed, provider limitations, and screenshots for UI changes.
- Releases should be versioned, reproducible, checksummed, and accompanied by concise release notes.

## Decision priorities

When requirements conflict, prefer in this order:

1. User security and privacy.
2. Honest representation of provider data.
3. Reliability and graceful degradation.
4. Cross-platform consistency.
5. Low resource usage.
6. Visual polish.

If a provider cannot expose a trustworthy usage figure, show an explicit unsupported or unavailable state and document why.
