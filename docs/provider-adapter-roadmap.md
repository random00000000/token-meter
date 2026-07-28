# Provider adapter capabilities and roadmap

Token Meter adapters preserve provider-specific units and return explicit states:
`connected`, `not-connected`, `not-installed`, `unsupported`, `unavailable`, or
`error`. Cached snapshots additionally carry `stale=true`. Unknown values remain
unknown. An adapter must not read prompts, source code, browser state, cookies, broad
shell history, or credentials.

## Capability matrix

| Provider | Safe local detection | Supported local usage source | Quota source | Current state |
| --- | --- | --- | --- | --- |
| Claude Code | `~/.claude` | Aggregate fields in `stats-cache.json` | None locally | Enabled; priority adapter |
| Codex | `~/.codex` | Bounded parsing of local `token_count` session events | Only rate limits present in those events | Enabled |
| Gemini CLI | `~/.gemini` path only | None accepted | Requires a future documented source | Experimental placeholder |
| Cursor | `~/.cursor` path only | None accepted | Requires a future documented API/admin source | Experimental placeholder |
| GitHub Copilot CLI | `~/.copilot` path only | None accepted | Requires a future documented API/admin source | Experimental placeholder |
| OpenCode | known config/data paths only | None accepted | No trustworthy provider-wide quota | Experimental placeholder |
| Ollama | `~/.ollama` path only | None; model/chat data is out of scope | Not applicable to the local runtime | Experimental placeholder |
| Grok | No local detection claimed | None | Requires explicit authorization for a documented API/admin integration | Hosted placeholder |

Experimental adapters are registered but feature-flagged off by default. Their only
current purpose is to distinguish `not-installed` from `unsupported`; they never emit
meters.

## Priorities

1. Harden Claude Code fixture coverage as its documented local schema evolves. Keep
   aggregate activity separate from subscription quota.
2. Maintain Codex bounded parsing and version-drift fixtures. Show a quota only when
   the local event explicitly reports one.
3. Promote a local-tool placeholder only after a stable aggregate usage source is
   documented and synthetic fixtures cover malformed and unknown versions.
4. Add hosted integrations (including Grok or organization-level tools) only through
   explicit opt-in connection flows, least-privilege authorization, secure OS
   credential storage, timeouts, and sanitized diagnostics.
5. Evaluate other ecosystems—such as Continue, Aider, Cline, and local inference
   servers—under the same rules. Installation or request logs alone do not establish
   a quota and must not be converted into one.

Adding one of these adapters should require implementing `UsageProvider`, declaring
`ProviderCapabilities`, registering it behind an explicit feature flag, and adding
sanitized fixture-driven contract tests. No widget change should be necessary.
